# Password Tester API (Password Strength & Pwned Checker API)

[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-green.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Microservicio de alta velocidad diseñado desde los principios de **Privacy-by-Design** y **Cero Conocimiento** ($k$-Anonymity) para evaluar la fortaleza de contraseñas y consultar su presencia en filtraciones masivas de seguridad.

---

## 🔒 ¿Cómo funciona el modelo de k-Anonymity y Cero Conocimiento?

Para proteger la privacidad del usuario, la API implementa el modelo de **k-Anonymity** (desarrollado originalmente por Troy Hunt para *Have I Been Pwned*):

1. **Sin Contraseñas en Texto Plano**: La contraseña **NUNCA** sale del dispositivo del usuario ni se envía por la red.
2. **K-Prefix Hashing**: El cliente calcula el hash SHA-256 localmente (ej. `21BD10018A45C4D1...`) y consulta únicamente los **primeros 5 caracteres hexadecimales del hash** (`GET /api/v1/pwned/range/21BD1`).
3. **Anonimato en la Multitud (k)**: Existen más de $1.04$ millones de prefijos posibles. La API responde con la lista de sufijos coincidentes con ese prefijo. **La API jamás sabe cuál de todas las contraseñas del grupo pertenecía al usuario**.
4. **Verificación Local**: La comparación final se realiza exclusivamente en el dispositivo del cliente.

---

## 🎯 Características Principales


- **Aceleración ASGI en Rust (`granian`) y Serialización Ultrarrápida (`orjson`)**: Servidor web ASGI nativo en Rust con serialización de respuestas JSON optimizada en C/Rust.
- **Servidor MCP (Model Context Protocol)**: Exposición de herramientas de evaluación e inspección k-Anonymity para agentes de Inteligencia Artificial (`app/mcp_server.py`).
- **Privacidad Absoluta ($k$-Anonymity & PII Zero)**: La contraseña **NUNCA** viaja en texto plano a la API ni se registra en logs. Hashing y filtrado de datos sensibles en el pipeline de auditoría.
- **Trazabilidad Distribuida (`X-Request-ID`)**: Generación y propagación automática de Correlation IDs en cabeceras de respuesta y logs de auditoría.
- **Cálculo de Entropía ($E = L \cdot \log_2 R$)**: Endpoint para evaluar la fortaleza de aleatoriedad en bits conforme al estándar **NIST SP 800-63B** (`POST /api/v1/strength/assess`).
- **Generador de Passphrases Seguras**: Endpoint para crear frases de contraseña memorables y de alta entropía (`POST /api/v1/generate/passphrase`).
- **Motores de Búsqueda Alternables (`SEARCH_ENGINE`)**:
  - `binary_mmap`: Búsqueda binaria $O(\log N)$ sobre archivos mapeados en RAM virtual ($< 0.5 \text{ ms}$).
  - `linear_text`: Lectura secuencial estándar $O(N)$.
- **Autenticación Híbrida Configurable**: Soporta modo de uso público o mediante cabecera `X-API-Key` (`REQUIRE_API_KEY=true`) y administración con `X-Admin-Token`.
- **Actualizaciones Automáticas & Persistencia Externa**: Tarea programada interna (Cron mensual) que actualiza el diccionario e indiza los datos en el Host (`./data`).
- **Docker Hardening**: Contenedor único multi-stage ejecutado bajo usuario no-root (`appuser`), capacidades del kernel eliminadas (`cap_drop: ALL`) y servidor Granian ASGI.
- **Auditoría de Logs Diarios**: Sistema de logs rotativos diarios a las 00:00 UTC con compresión `.zip` y 30 días de retención en `./data/logs/app.log`.

---

## 📊 Resultados de Benchmark y Rendimiento ($N = 1,000,000$)

Evaluación experimental realizada sobre el conjunto de datos de **1,000,000 de contraseñas** (`SecLists xato-1M`) en un contenedor Docker con **1 GB RAM** y **2 vCPUs**:

| Métrica / Indicador | Resultado Empírico Observado | Impacto en Arquitectura |
| :--- | :---: | :--- |
| **Aceleración Algorítmica (*Speedup*)** | **$22.82\times$ más rápido** | $O(\log N)$ frente a $O(N)$ lineal ($0.11 \text{ ms}$ vs $2.58 \text{ ms}$) |
| **Ahorro de I/O por Filtro de Bloom** | **$27.72\%$ de reducción** | Intercepta consultas inexistentes en RAM sin tocar disco ($0 \text{ I/O}$) |
| **Throughput Máximo (RPS HTTP)** | **$239.39 \text{ req/seg}$** | $100\%$ de éxito HTTP 200 en peticiones concurrentes simultáneas |
| **Consumo de RAM (1M Registros)** | **$374.45 \text{ MB}$** | Ocupa únicamente el $36.57\%$ del tope asignado de 1 GB de RAM |
| **Resiliencia ante Ataques (Fuzzing/SQLi)** | **$100.0\%$ rechazo seguro** | $0\%$ crashes de servidor frente a cargas anómalas |

*Para consultar la metodología completa y tablas en formato publicación IEEE/Springer, revisa el [`Reporte de Pruebas`](./docs/reporte_de_pruebas.md).*

## 📂 Estructura del Proyecto

```text
password-tester-api/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── endpoints/
│   │       │   └── password.py      # Endpoints: /strength/assess, /pwned/range, /generate/passphrase, /stats, /admin/reload-dictionary
│   │       └── router.py
│   ├── core/
│   │   ├── auth.py                  # Dependencias de autenticación (X-API-Key y X-Admin-Token)
│   │   ├── config.py                # Configuración Pydantic Settings
│   │   ├── error_handlers.py        # Manejadores uniformes de errores HTTP y validaciones
│   │   ├── logger.py                # Logging rotativo diario con loguru
│   │   ├── scheduler.py             # Planificador cron de tareas en segundo plano (APScheduler)
│   │   └── security_headers.py      # Middleware de cabeceras de seguridad OWASP
│   ├── services/
│   │   ├── entropy.py               # Entropía de Shannon e integración con zxcvbn
│   │   ├── passphrase_generator.py  # Generador criptográfico de passphrases (secrets)
│   │   └── pwned_service.py         # Motores de búsqueda (binary_mmap y linear_text)
│   └── main.py                      # Aplicación FastAPI con Lifespan
├── data/
│   ├── passwords_raw.txt            # Diccionario base en Host (volumen persistente)
│   ├── index/                       # Índices sharded ordenados lexicográficamente (Host)
│   └── logs/                        # Logs diarios rotativos (Host)
├── docker/
│   ├── Dockerfile                   # Dockerfile multi-stage hardened (no-root appuser)
│   ├── docker-compose.yml           # Compose con binding 127.0.0.1 y volumen rw
│   └── nginx.conf                   # Reverse proxy NGINX con Rate Limiting
├── docs/
│   ├── arquitectura.md              # Especificación de arquitectura y diagramas Mermaid
│   ├── api-contract.md              # Contrato REST, esquemas JSON y códigos de error
│   └── guia-cliente.md              # Guía de integración en JS/Python con k-Anonymity
├── scripts/
│   └── build_index.py               # Script ETL de descarga e indización
├── tests/
│   └── test_api.py                  # Pruebas unitarias e integración (Pytest)
├── .env.example
├── .gitignore
├── LICENSE                          # Licencia MIT con cláusulas LFPDPPP y Disclaimer
├── requirements.txt
└── README.md
```


---

## ⚡ Inicio Rápido en Desarrollo Local

### 1. Requisitos Previos
- Python 3.11+
- Git

### 2. Instalación y Ejecución

```bash
# Clonar el repositorio e ingresar al directorio
git clone https://github.com/tu-usuario/password-tester-api.git
cd password-tester-api

# Crear y activar entorno virtual
python3 -m venv venv
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt

# Copiar variables de entorno
cp .env.example .env

# Generar el diccionario inicial e índices (muestra 10k)
PYTHONPATH=. python3 scripts/build_index.py

# Iniciar servidor de desarrollo
PYTHONPATH=. uvicorn app.main:app --reload --port 8000
```

Accede al Dashboard Web Interactivo en: `http://localhost:8000/` o `http://localhost:8000/dashboard`  
Accede a la documentación Swagger UI en: `http://localhost:8000/docs`

---

## 📌 Catálogo Consolidado de Endpoints

| Ruta / Endpoint | Método | Autenticación | Descripción |
| :--- | :---: | :---: | :--- |
| **`/`** / **`/dashboard`** | `GET` | Pública | Dashboard Web Interactivo (Client-Side SHA-256 $k$-Anonymity UI) |
| **`/docs`** / **`/redoc`** | `GET` | Pública | Documentación de API interactiva Swagger OpenAPI y ReDoc |
| **`/metrics`** | `GET` | Pública | Métricas de observabilidad en formato Prometheus |
| **`/health`** | `GET` | Pública | Check de disponibilidad y liveness del sistema |
| **`/api/v1/pwned/range/{prefix}`** | `GET` | Híbrida (`X-API-Key`) | Consulta $k$-Anonymity de contraseñas filtradas (5 hex) |
| **`/api/v1/strength/assess`** | `POST` | Híbrida (`X-API-Key`) | Análisis de entropía de Shannon ($E = L \cdot \log_2 R$) y fortaleza NIST |
| **`/api/v1/generate/passphrase`** | `POST` | Híbrida (`X-API-Key`) | Generador criptográfico de passphrases multi-idioma |
| **`/api/v1/stats`** | `GET` | Pública | Métricas de uso de RAM (cgroups v2), motor activo y buckets |
| **`/api/v1/admin/reload-dictionary`**| `POST` | `X-Admin-Token` | Inicia descarga e indización en segundo plano ($202\text{ Accepted}$) |
| **`/api/v1/admin/download-status`** | `GET` | `X-Admin-Token` | Monitorea el progreso (%), velocidad (MB/s) y ETA de la descarga |

---

## 🧪 Pruebas Automatizadas

```bash
source venv/bin/activate
PYTHONPATH=. pytest tests/
```

---

## 🐳 Despliegue con Docker

```bash
# Iniciar servicios con Docker Compose
docker-compose -f docker/docker-compose.yml up --build -d

# Comprobar estado y logs del contenedor
docker logs -f password_tester_api
```

---

## 📖 Documentación Completa

Para una inmersión profunda en la arquitectura, ciberseguridad, contratos de API e integración cliente, consulta la documentación oficial en el directorio `docs/`:

- 🛡️ **[Matriz Consolidada de Ciberseguridad, Privacidad y Hardening](./docs/seguridad.md)**
- 🏗️ **[Documento de Arquitectura y Especificación Técnica](./docs/arquitectura.md)**
- 📑 **[Contrato de API, Esquemas JSON y Manejo de Errores](./docs/api-contract.md)**
- 💻 **[Guía de Integración Cliente (Ejemplos JS/Python con k-Anonymity)](./docs/guia-cliente.md)**
- 📊 **[Reporte Consolidado de Pruebas Experimentales y Rendimiento Científico](./docs/reporte_de_pruebas.md)**
- 🚀 **[Guía de Despliegue a Escala Masiva, NGINX, HAProxy y Kubernetes](./docs/despliegue_escala_masiva.md)**

---


---

## 📜 Licencia y Atribución

Este proyecto se distribuye bajo la **Licencia MIT**. Es código de uso libre, abierto y gratuito.

### 📌 Condición de Uso y Atribución de Autoría
En caso de utilizar, modificar, publicar o redistribuir este código o API en otros proyectos académicos, comerciales o de software libre, se solicita mantener la debida mención o atribución de autoría al **MC. José Alonso Macías Montoya** y a la **Universidad Politécnica de Chiapas**.

### ⚖️ Marco Legal y Protección de Datos Personales
- **Cumplimiento de la LFPDPPP (México)**: Esta API ha sido diseñada bajo la arquitectura *Stateless* (Sin Persistencia). Todo el procesamiento de datos se efectúa en memoria volátil únicamente durante la ejecución del ciclo de solicitud/respuesta HTTP. La aplicación no escribe en bases de datos ni registra en archivos de log ningún dato personal (*Zero PII Logging*).
- **Responsabilidad del Usuario / Implementador**: Cualquier persona física o moral que despliegue, aloje o publique esta API como un servicio hacia terceros (público en general o clientes) asume de forma exclusiva el carácter de "Responsable del Tratamiento de Datos Personales" en apego a la Ley Federal de Protección de Datos Personales en Posesión de los Particulares (LFPDPPP) y las disposiciones del INAI, quedando obligada a publicar su propio Aviso de Privacidad y contar con el consentimiento de sus usuarios.
- **Deslinde de Responsabilidad (Disclaimer)**: El autor (**MC. José Alonso Macías Montoya**) y la **Universidad Politécnica de Chiapas** quedan completamente liberados de cualquier responsabilidad legal, civil, administrativa, penal o comercial derivada del uso, mal uso, almacenamiento indebido o tratamiento no autorizado de información que realicen terceros utilizando esta herramienta de código abierto.

### 📚 Atribución y Licencias de Diccionarios y Recursos de Terceros
Esta aplicación integra y/o consume los siguientes proyectos y conjuntos de datos de código abierto bajo sus respectivas licencias permisivas:

1. **SecLists Password Dictionaries** ([SecLists Github](https://github.com/danielmiessler/SecLists)):
   - **Autor / Mantenedor**: Daniel Miessler, Jason Haddix y la comunidad de SecLists.
   - **Licencia**: **MIT License** (Copyright (c) Daniel Miessler).
   - **Uso**: Diccionario base de contraseñas expuestas ($1,000,000$ de entradas) utilizado en la evaluación $k$-Anonymity bajo lineamientos **NIST SP 800-63B** (Sección 5.1.1.2).

2. **EFF Wordlists para Passphrases** ([EFF Deeplinks](https://www.eff.org/deeplinks/2016/07/new-wordlists-random-passphrases)):
   - **Autor / Mantenedor**: Electronic Frontier Foundation (EFF).
   - **Licencia**: **Creative Commons Attribution 3.0 US (CC BY 3.0 US)**.
   - **Uso**: Diccionarios de palabras aleatorias de alta entropía para el generador criptográfico de frases de contraseña (ES, EN, FR, DE, PT).

3. **zxcvbn - Estimador de Fortaleza de Contraseñas** ([Dropbox zxcvbn](https://github.com/dropbox/zxcvbn)):
   - **Autor / Mantenedor**: Dropbox, Inc. (Dan Wheeler).
   - **Licencia**: **MIT License** (Copyright (c) 2012 Dropbox, Inc.).
   - **Uso**: Estimación heurística de patrones y entropía de Shannon.

4. **Fuentes Tipográficas Web**:
   - **Inter, Outfit, & JetBrains Mono** (Google Fonts): Licenciadas bajo **SIL Open Font License 1.1** y **Apache License 2.0**.

5. **Frameworks y Librerías Backend**:
   - **FastAPI, Starlette, Pydantic, Uvicorn, APScheduler, SlowAPI, Loguru, Prometheus Instrumentator**: Licenciadas bajo **MIT License** y **BSD License**.

6. **Componentes de Infraestructura**:
   - **Python 3.11/3.14 (PSFL)**, **Docker (Apache 2.0)**, **NGINX (BSD 2-Clause)** y **HAProxy (GPLv2 / LGPLv2.1)**.

