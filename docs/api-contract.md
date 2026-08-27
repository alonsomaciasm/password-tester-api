# Especificación de Contrato de API y Manejo de Errores: Password Tester API

Este documento define la especificación técnica OpenAPI/REST, los esquemas de petición/respuesta (JSON) y el estándar uniforme para el manejo de errores y auditoría por logs.

---

## 1. Estándar de Respuestas y Formato Global

Todas las respuestas de la API utilizan la cabecera `Content-Type: application/json` con serialización binaria nativa en Rust via `orjson`.

Adicionalmente, cada petición incluye y retorna un identificador de trazabilidad único en la cabecera `X-Request-ID`.

### 1.0 Integración MCP (Model Context Protocol)
El archivo `app/mcp_server.py` expone las herramientas `assess_password_strength`, `check_pwned_k_anonymity` y `generate_secure_passphrase` vía stdio para consumo por agentes de IA.

### 1.1 Estructura Estándar de Respuesta Exitosa
```json
{
  "status": "success",
  "data": { ... }
}
```

### 1.2 Estructura Estándar de Respuesta de Error
Todas las respuestas de error (status HTTP $4xx$ y $5xx$) siguen una estructura JSON profesional y uniforme:

```json
{
  "status": "error",
  "code": 400,
  "error_code": "BAD_REQUEST",
  "message": "Descripción clara y legible para el cliente.",
  "details": [
    {
      "field": "body -> prefix",
      "issue": "El prefijo debe contener exactamente 5 caracteres hexadecimales."
    }
  ]
}
```

---

## 2. Catálogo Completo de Códigos de Error HTTP

| Código HTTP | `error_code` | Descripción / Causa |
| :--- | :--- | :--- |
| **`400 Bad Request`** | `BAD_REQUEST` | El formato del prefijo $k$-Anonymity no es válido (ej. no es hexadecimal o tiene longitud diferente de 5). |
| **`401 Unauthorized`** | `UNAUTHORIZED` | Se requiere API Key (`REQUIRE_API_KEY=true`) y la cabecera `X-API-Key` falta o es incorrecta. |
| **`403 Forbidden`** | `FORBIDDEN` | La cabecera `X-Admin-Token` no es válida o falta al intentar consumir endpoints de administración (`/admin/*`). |
| **`404 Not Found`** | `RESOURCE_NOT_FOUND` | La ruta o recurso solicitado no existe en la API. |
| **`405 Method Not Allowed`** | `METHOD_NOT_ALLOWED` | Se utilizó un método HTTP no permitido para el endpoint (ej. `POST` en `/health`). |
| **`422 Unprocessable`** | `VALIDATION_ERROR` | Los datos enviados en el cuerpo JSON o parámetros de consulta violan las reglas de validación Pydantic. |
| **`429 Too Many Requests`** | `RATE_LIMIT_EXCEEDED` | Se ha superado la cuota de peticiones por minuto configurada (Rate Limiting por IP). |
| **`500 Internal Error`** | `INTERNAL_SERVER_ERROR` | Ocurrió un fallo no controlado en el servidor. Se registra en el log rotativo diario sin exponer datos sensibles. |


---

## 3. Autenticación y Modo Híbrido (API Keys & Admin Tokens)

La API implementa un modelo de **autenticación híbrida configurable** desde el archivo `.env`:

### 3.1 Modo Cliente (`X-API-Key`)
- **Configuración**: `REQUIRE_API_KEY=false` (Acceso público) o `REQUIRE_API_KEY=true` (Exige cabecera `X-API-Key`).
- **Cabecera HTTP**: `X-API-Key: tu_secret_client_key`
- **Comportamiento si es inválida (`401 Unauthorized`)**:
  ```json
  {
    "status": "error",
    "code": 401,
    "error_code": "UNAUTHORIZED",
    "message": "API Key inválida o no proporcionada en la cabecera 'X-API-Key'.",
    "details": []
  }
  ```

### 3.2 Modo Administración (`X-Admin-Token`)
- **Cabecera HTTP**: `X-Admin-Token: tu_secret_admin_token`
- **Comportamiento si es inválida (`403 Forbidden`)**:
  ```json
  {
    "status": "error",
    "code": 403,
    "error_code": "FORBIDDEN",
    "message": "Token de administrador no válido o no proporcionado en la cabecera 'X-Admin-Token'.",
    "details": []
  }
  ```

---

## 4. Catálogo Completo de Endpoints de la API (API Contract)

### 4.1 `GET /` y `GET /dashboard` - Dashboard Web Interactivo
Interfaz gráfica web para probar de forma interactiva la privacidad $k$-Anonymity en el navegador (client-side SHA-256), generar frases de contraseña, medir entropía NIST y visualizar el estado del servidor.

- **Método**: `GET`
- **Autenticación**: Pública
- **Tipo de Contenido**: `text/html`

---

### 4.2 `GET /docs` y `GET /redoc` - Documentación OpenAPI Intermitente
Interfaz interactiva de exploración y pruebas de API generada automáticamente con Swagger UI y ReDoc.

- **Método**: `GET`
- **Autenticación**: Pública
- **Tipo de Contenido**: `text/html`

---

### 4.3 `GET /metrics` - Métricas de Prometheus
Endpoint de telemetría y observabilidad en tiempo real para integración con Prometheus y Grafana.

- **Método**: `GET`
- **Autenticación**: Pública
- **Tipo de Contenido**: `text/plain`

---

### 4.4 `GET /health` - Estado de Salud
Verifica la disponibilidad de la API y la versión desplegada.

- **Método**: `GET`
- **Autenticación**: Pública
- **Rate Limit**: 100/minuto

---

### 4.2 `GET /api/v1/pwned/range/{prefix}` - k-Anonymity Range Search
Consulta si una contraseña ha sido expuesta utilizando el modelo de cero conocimiento $k$-Anonymity.

- **Método**: `GET`
- **Autenticación**: Híbrida (`X-API-Key` si `REQUIRE_API_KEY=true`)
- **Parámetros de Ruta**: `prefix` (5 caracteres HEX).

---

### 4.3 `POST /api/v1/strength/assess` - Evaluación de Fortaleza y Entropía
Calcula la entropía de Shannon ($E = L \cdot \log_2 R$) y evalúa patrones mediante `zxcvbn`.

- **Método**: `POST`
- **Autenticación**: Híbrida (`X-API-Key` si `REQUIRE_API_KEY=true`)

---

### 4.4 `POST /api/v1/generate/passphrase` - Generador de Passphrases Seguras (NIST SP 800-63B)
Genera frases de contraseña memorables y de alta entropía.

- **Método**: `POST`
- **Autenticación**: Híbrida (`X-API-Key` si `REQUIRE_API_KEY=true`)

#### Ejemplo de Petición JSON (Envío):
```json
{
  "word_count": 4,
  "language": "es",
  "include_number": true,
  "separator": "-"
}
```

#### Ejemplo de Respuesta Exitosa (`200 OK`):
```json
{
  "passphrase": "bosque-viento-faro-cristal-42",
  "word_count": 4,
  "language": "es",
  "length": 29,
  "entropy_bits": 59.62,
  "rating": "STRONG"
}
```

---

### 4.5 `GET /api/v1/stats` - Estadísticas del Sistema
Devuelve el estado operativo de los índices, el motor de búsqueda en uso y la URL del diccionario.

- **Método**: `GET`
- **Autenticación**: Pública

#### Ejemplo de Respuesta Exitosa (`200 OK`):
```json
{
  "total_sharded_buckets": 256,
  "search_engine": "binary_mmap",
  "require_api_key_auth": false,
  "dictionary_url": "https://raw.githubusercontent.com/danielmiessler/SecLists/master/Passwords/Common-Credentials/10k-most-common.txt"
}
```

---

### 4.6 `GET /api/v1/admin/download-status` - Estado de Descarga e Indización (Admin)
Consulta el porcentaje de avance (%), velocidad (`MB/s`) y tiempo estimado restante (ETA) de descargas masivas en segundo plano.

- **Método**: `GET`
- **Autenticación**: Estricta (`X-Admin-Token` obligatorio)

#### Ejemplo de Respuesta Exitosa (`200 OK`):
```json
{
  "status": "DOWNLOADING",
  "progress_percent": 45.2,
  "downloaded_bytes": 473928192,
  "total_bytes": 1048576000,
  "speed_mbps": 12.5,
  "eta_seconds": 45.9,
  "message": "Descargando: 45.2% | 12.5 MB/s",
  "error": null
}
```

---

### 4.7 `POST /api/v1/admin/reload-dictionary` - Recarga Asíncrona de Diccionario (Admin)
Inicia la descarga e indización en segundo plano de manera no bloqueante.

- **Método**: `POST`
- **Autenticación**: Estricta (`X-Admin-Token` obligatorio)

#### Ejemplo de Respuesta Exitosa (`202 Accepted`):
```json
{
  "status": "accepted",
  "message": "Proceso de descarga e indización iniciado en segundo plano. Consulta el avance en GET /admin/download-status."
}
```

---

## 5. Registro de Logs Diarios y Auditoría del Sistema

El sistema implementa una arquitectura de observabilidad y auditoría de logs rotativos diarios a través de `loguru` y un middleware de acceso HTTP (`AccessLogMiddleware`).

### 5.1 Política de Privacidad en Logs (Zero Data Leakage)
- **Cuerpos de Petición Omisión Absoluta**: Se prohíbe explícitamente escribir payloads JSON en los logs para garantizar que contraseñas o datos sensibles jamás se almacenen en disco.
- **Tracebacks Seguros**: Configurado con `diagnose=False` para evitar que variables en memoria se vuelquen en los tracebacks ante un error `500`.

### 5.2 Ubicación y Rotación
- **Ruta de Almacenamiento**: `./data/logs/app.log` (volumen del Host fuera del contenedor).
- **Rotación**: Todos los días a las **00:00 UTC**.
- **Retención**: 30 días con compresión `.zip` (`app.2026-08-13_1.log.zip`).

### 5.3 Formato de Líneas de Log de Acceso HTTP
```text
2026-08-14 13:10:25.123 | INFO     | app.core.access_logger:dispatch:20 - HTTP GET /api/v1/pwned/range/21BD1 | Status: 200 | Duration: 0.38ms | IP: 127.0.0.1
2026-08-14 13:10:26.456 | WARNING  | app.core.error_handlers:validation_exception_handler:48 - Validation error on /api/v1/pwned/range/123: [{'loc': ('path', 'prefix'), 'msg': 'String should have at least 5 characters'}]
```


