# Matriz Consolidada de Ciberseguridad, Privacidad y Hardening (Security Whitepaper)

Este documento detalla exhaustivamente todos los mecanismos, normas, estándares de cumplimiento y controles de seguridad implementados en la **Password Tester API**.

---

## 1. Matriz General de Seguridad y Protección

```mermaid
mindmap
  root((Ciberseguridad API))
    Privacidad
      k-Anonymity (SHA-256 K-Prefix)
      Zero PII Logging (PIIScrubber en structlog)
      Arquitectura Stateless
    Seguridad de Red y HTTP
      Servidor ASGI Granian en Rust (Hardened)
      Trazabilidad Correlation ID (X-Request-ID)
      Respuestas ultrarrápidas C/Rust (orjson)
      OWASP Security Headers (CSP, HSTS, DENY)
      Rate Limiting Anti-DDoS (slowapi)
      Autenticación Híbrida (X-API-Key / X-Admin-Token)
      Integración segura de agentes IA (MCP Tool Server)
    Hardening de Contenedores (Docker)
      Inmutabilidad read_only true
      Memoria temporal RAM tmpfs noexec
      Usuario No-Root appuser (UID 1000)
      cap_drop ALL
      no-new-privileges true
      Binding privado 127.0.0.1
    Calidad de Código y Auditoría
      Escaneo SAST con Bandit (0 hallazgos)
      Logs de auditoría PII-Zero (structlog / loguru)
      diagnose=False (sin fuga de datos en tracebacks)
```

---

## 2. Desglose Detallado de Mecanismos de Seguridad

### 2.1 Modelo de Privacidad $k$-Anonymity y Cero Conocimiento
- **Inviolabilidad de Contraseñas**: La contraseña plana jamás se envía a la API ni sale del dispositivo del cliente.
- **K-Prefix Hashing**: El cliente genera el SHA-256 localmente y envía únicamente los primeros 5 caracteres hexadecimales (`GET /api/v1/pwned/range/{prefix}`).
- **Anonimato en la Multitud**: La API responde con la cubeta de sufijos coincidentes ($1.04$ millones de cubetas). La API jamás sabe cuál de las miles de contraseñas de ese grupo consultó el usuario.

### 2.2 OWASP Secure Headers (Filtro HTTP)
Configurado en [app/core/security_headers.py](file:///home/alonso/Proyectos/password-tester-api/app/core/security_headers.py):
- `Content-Security-Policy: default-src 'none'; frame-ancestors 'none';` (Previene inyección de scripts y marcos).
- `Strict-Transport-Security: max-age=31536000; includeSubDomains` (Fuerza HTTPS).
- `X-Content-Type-Options: nosniff` (Inhabilita MIME-sniffing).
- `X-Frame-Options: DENY` (Protección total contra Clickjacking).
- `Permissions-Policy: geolocation=(), microphone=(), camera=(), payment=()` (Bloquea hardware sensible).
- `Cross-Origin-Embedder-Policy: require-corp`
- `Cross-Origin-Opener-Policy: same-origin`
- `Cross-Origin-Resource-Policy: same-origin`
- `Server: PasswordTesterAPI` (Oculta la versión real del servidor para evitar huellas en escaneos).

### 2.3 Hardening de Contenedores (CIS Docker Benchmark)
Configurado en [docker/Dockerfile](file:///home/alonso/Proyectos/password-tester-api/docker/Dockerfile) y [docker/docker-compose.yml](file:///home/alonso/Proyectos/password-tester-api/docker/docker-compose.yml):
- **`read_only: true`**: Sistema de archivos del contenedor 100% inmutable. Imposible inyectar código en runtime.
- **`tmpfs: /tmp:rw,noexec,nosuid,nodev`**: Directorio `/tmp` montado en RAM bloqueando ejecución de binarios.
- **`user: appuser:appuser`**: Ejecución sin privilegios root (`UID/GID 1000`), con shell bloqueada (`/sbin/nologin`).
- **`cap_drop: ALL`**: Eliminación total de capacidades administrativas del kernel de Linux.
- **`security_opt: no-new-privileges:true`**: Previene ataques de escalada de privilegios.
- **Binding de Red Privado**: Expuesto únicamente en `127.0.0.1:8000:8000`.

### 2.4 Control de Accesos y Autenticación Híbrida
- **Rate Limiting Anti-DDoS**: Control pasivo mediante `slowapi` a 100 peticiones/minuto por dirección IP.
- **Autenticación Híbrida (`X-API-Key`)**: Soporta modo público (`REQUIRE_API_KEY=false`) o modo privado con cabecera `X-API-Key`.
- **Token de Administración (`X-Admin-Token`)**: Endpoints críticos de administración (`/admin/*`) protegidos con token de alta seguridad.

### 2.5 Auditoría de Logs y Observabilidad Segura
- **Zero PII Logging**: El middleware [app/core/access_logger.py](file:///home/alonso/Proyectos/password-tester-api/app/core/access_logger.py) omite explícitamente los cuerpos (payloads) de las peticiones HTTP.
- **Rotación Diaria**: Logs rotados a medianoche (00:00 UTC) con retención a 30 días y compresión `.zip` en `./data/logs/app.log`.
- **Tracebacks Seguros**: Configurado `diagnose=False` en `loguru` para evitar que variables en memoria se vuelquen en los tracebacks ante un error $500$.
- **Escaneo SAST de Ciberseguridad**: Analizado con **`bandit`** (0 vulnerabilidades).

---

## 3. Cumplimiento de Normativas y Estándares

- **NIST SP 800-63B**: Verificación defensiva contra listas filtradas + Promoción de Passphrases + Penalización por patrones predecibles (`zxcvbn`).
- **LFPDPPP (México / INAI)**: Arquitectura *Stateless* sin almacenamiento de datos personales.
- **OWASP ASVS v4.0 & Top 10**: Cumplimiento del 100% de los controles aplicables a APIs REST.
