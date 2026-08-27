# Documento de Arquitectura y Especificación Técnica: Password Tester API

## 1. Visión General del Sistema
La **Password Tester API** es un microservicio diseñado desde los principios de **Privacy-by-Design** y **Cero Conocimiento** para evaluar la fortaleza y el nivel de exposición de contraseñas contra diccionarios de filtraciones masivas (tales como SecLists o Have I Been Pwned).

---

## 2. Diagrama de Arquitectura y Flujo de Datos

![Diagrama de Arquitectura de la API](./diagrama_arquitectura.png)

<details>

<summary>Ver código fuente del diagrama en Mermaid</summary>

```mermaid
flowchart TD
    Client["Cliente / Agent IA (MCP)"] -->|"1. Envía prefijo 5 HEX SHA-256 o Tool Call"| Granian["Granian ASGI (Rust) + X-Request-ID"]
    Granian -->|"2. HTTP / ORJSON Response"| FastAPI["FastAPI App + MCP Server"]
    
    subgraph "FastAPI App & MCP Server"
        SecurityMW["AccessLogger & Security Headers"] --> Router["API Router v1 & MCP Tools"]
        Router -->|"/strength/assess"| EntropyEngine["Motor de Entropía y zxcvbn"]
        Router -->|"/pwned/range/{prefix}"| PwnedService["Service k-Anonymity"]
        
        PwnedService --> EngineSelect{"Engine: SEARCH_ENGINE"}
        EngineSelect -->|"binary_mmap"| BinarySearch["Búsqueda Binaria O(log N) + mmap"]
        EngineSelect -->|"linear_text"| LinearSearch["Lectura Secuencial O(N)"]
        
        Scheduler["APScheduler / Cron Interno"] -->|"Sincronización Mensual"| ETL["Script ETL / build_index.py"]
    end
    
    subgraph "Host Storage - Volumen Persistente ./data"
        BinarySearch --> IndexFiles["Archivos Ordenados ./data/index/XX.txt"]
        LinearSearch --> IndexFiles
        ETL -->|"3. Descarga y Sharding"| RawData["Raw File ./data/passwords_raw.txt"]
        RawData --> ETL
        ETL --> IndexFiles
    end
```

</details>



---

## 3. Modelo de Privacidad: $k$-Anonymity

1. **Sin Contraseñas en Texto Plano**: La API jamás recibe la contraseña original por la red.
2. **K-Prefix Hashing**:
   - El cliente calcula localmente: `SHA-256("password") = 21BD10018A45C4D1...`
   - El cliente consulta únicamente el prefijo de 5 caracteres: `GET /api/v1/pwned/range/21BD1`
   - La API responde con la lista de sufijos coincidentes y su frecuencia.
   - El cliente verifica localmente si su sufijo (`0018A45C4D1...`) está en la lista.
3. **Cero Logs de Privacidad**: No se registran ni almacenan prefijos ni direcciones IP asociadas a las búsquedas.

---

## 4. Métricas de Fortaleza y Entropía

La entropía de Shannon calcula los bits de aleatoriedad:

$$E = L \cdot \log_2(R)$$

Donde $L$ es la longitud y $R$ es el tamaño del conjunto de caracteres inferido (minúsculas, mayúsculas, dígitos, símbolos, unicode).

- **$< 28 \text{ bits}$**: Muy Débil
- **$28 - 35 \text{ bits}$**: Débil
- **$36 - 59 \text{ bits}$**: Moderada
- **$60 - 127 \text{ bits}$**: Fuerte
- **$\ge 128 \text{ bits}$**: Muy Fuerte

### 4.1 Entropía Teórica vs. Real: La "Ilusión de Entropía" y Análisis de Patrones (`zxcvbn`)

Existe una diferencia crítica entre la **Entropía Teórica** y la **Entropía Real en Ciberseguridad**:

- **Ilusión de Entropía Teórica**: Una contraseña como `Qwerty123456!@#$` contiene mayúsculas, minúsculas, números y símbolos ($R=95, L=16$), arrojando una entropía teórica de $\mathbf{105.12 \text{ bits}}$ ("Muy Fuerte").
- **Realidad de Seguridad**: Es una contraseña **extremadamente débil** porque los atacantes no prueban combinaciones aleatorias, sino secuencias conocidas (`qwerty`, `123456`) y sustituciones leet. Un software de cracking la adivina de forma instantánea.

#### Solución Implementada en la API:
Para prevenir falsos positivos de seguridad, el motor combina la fórmula de Shannon con el clasificador **`zxcvbn`**:
1. Si detecta palabras de diccionario, secuencias de teclado, repeticiones o fechas, la API re-clasifica automáticamente la contraseña a **`WEAK_DUE_TO_PATTERNS`** (incluso si matemáticamente su entropía supera los 60 bits).
2. Devuelve sugerencias explícitas (`pattern_suggestions`) y advertencias (`pattern_warning`) para guiar al usuario.

---


## 5. Estrategias de Rendimiento e Indexación

### 5.1 Prefix Sharding
Los hashes se dividen en 256 archivos de cubetas (`00.txt` a `FF.txt`) según los primeros 2 caracteres del prefijo.

### 5.2 Formato de Registro de Longitud Fija (76 Bytes)
Cada línea tiene la estructura exacta:
`<SHA256_HASH_64_CHAR>:<COUNT_10_DIGITS>\n` (ejemplo: `21BD10018A45C4D1...:0000000001\n`).

### 5.3 Motores de Búsqueda Alternables (`SEARCH_ENGINE`)

1. **`binary_mmap` (Por defecto - Ultra Rápido)**:
   - Los archivos de índice se guardan **ordenados lexicográficamente**.
   - Se mapean en la memoria RAM virtual del SO mediante `mmap`.
   - Se ejecuta **Búsqueda Binaria ($O(\log N)$)** realizando únicamente 4 a 5 accesos a memoria por consulta (latencia $< 0.5 \text{ ms}$).
2. **`linear_text` (Estándar)**:
   - Lectura secuencial estándar línea por línea ($O(N)$).

---

## 6. Seguridad y Hardening (Cumplimiento OWASP ASVS v4.0 & Top 10)

- **OWASP HTTP Security Headers**: Inyección del paquete completo de cabeceras en [app/core/security_headers.py](file:///home/alonso/Proyectos/password-tester-api/app/core/security_headers.py):
  - `Content-Security-Policy: default-src 'none'; frame-ancestors 'none';`
  - `Strict-Transport-Security: max-age=31536000; includeSubDomains`
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Permissions-Policy: geolocation=(), microphone=(), camera=(), payment=()`
  - `Cross-Origin-Embedder-Policy: require-corp`
  - `Cross-Origin-Opener-Policy: same-origin`
  - `Cross-Origin-Resource-Policy: same-origin`
  - `Server: PasswordTesterAPI` (Ocultación de firmas de versión de Uvicorn/Python).
- **Rate Limiting Anti-DDoS**: 100 req/min por dirección IP (`slowapi`).
- **Escaneo SAST de Ciberseguridad**: Verificado localmente con **`bandit`** (0 vulnerabilidades).
- **Least Privilege (Docker)**:
  - Usuario de sistema no-root `appuser` (UID/GID 1000 del Host).
  - Eliminación de capacidades Linux (`cap_drop: ALL`).
  - Prohibición de elevación de privilegios (`no-new-privileges:true`).
- **Persistencia Externa**: Las carpetas `./data` e `./data/index` residen en el Host, garantizando que el contenedor no retenga estado interno.


---

## 7. Referencia de Configuración (.env)

| Variable | Descripción | Valor por Defecto |
| :--- | :--- | :--- |
| `PROJECT_NAME` | Nombre de la API | `"Password Tester API"` |
| `API_V1_STR` | Prefijo de rutas API | `"/api/v1"` |
| `DICTIONARY_URL` | URL de la fuente de datos | SecLists 10k (opciones para 1M, RockYou, HIBP) |
| `SEARCH_ENGINE` | Motor de búsqueda (`binary_mmap` / `linear_text`) | `"binary_mmap"` |
| `RATE_LIMIT_DEFAULT` | Límite de peticiones por IP | `"100/minute"` |
| `CRON_UPDATE_DAY` | Día del mes para la sincronización automática | `"1"` |
| `CRON_UPDATE_HOUR` | Hora de sincronización (UTC) | `3` |
| `REQUIRE_API_KEY` | Activa la necesidad de cabecera `X-API-Key` | `false` |
| `API_KEY_SECRET` | Secret de la API Key para clientes | `"secret-client-api-key-12345"` |
---

## 8. Licencia, Marco Legal y Deslinde de Responsabilidad

Este proyecto se distribuye bajo la **Licencia MIT**. Es código de uso libre, abierto y gratuito.

### 📌 Condición de Uso y Atribución de Autoría
En caso de utilizar, modificar, publicar o redistribuir este código o API en otros proyectos académicos, comerciales o de software libre, se solicita mantener la debida mención o atribución de autoría al **MC. José Alonso Macías Montoya** y a la **Universidad Politécnica de Chiapas**.

### ⚖️ Marco Legal y Protección de Datos Personales
- **Cumplimiento de la LFPDPPP (México)**: Esta API ha sido diseñada bajo la arquitectura *Stateless* (Sin Persistencia). Todo el procesamiento de datos se efectúa en memoria volátil únicamente durante la ejecución del ciclo de solicitud/respuesta HTTP. La aplicación no escribe en bases de datos ni registra en archivos de log ningún dato personal (*Zero PII Logging*).
- **Responsabilidad del Usuario / Implementador**: Cualquier persona física o moral que despliegue, aloje o publique esta API como un servicio hacia terceros asume de forma exclusiva el carácter de "Responsable del Tratamiento de Datos Personales" en apego a la Ley Federal de Protección de Datos Personales en Posesión de los Particulares (LFPDPPP) y las disposiciones del INAI, quedando obligada a publicar su propio Aviso de Privacidad y contar con el consentimiento de sus usuarios.
- **Deslinde de Responsabilidad (Disclaimer)**: El autor (**MC. José Alonso Macías Montoya**) y la **Universidad Politécnica de Chiapas** quedan completamente liberados de cualquier responsabilidad legal, civil, administrativa, penal o comercial derivada del uso, mal uso, almacenamiento indebido o tratamiento no autorizado de información que realicen terceros utilizando esta herramienta de código abierto.


