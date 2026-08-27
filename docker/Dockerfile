# Stage 1: Build virtual environment
FROM python:3.11-slim as builder

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir -r requirements.txt

# Stage 2: Hardened Runtime Environment (CIS Benchmark compliant)
FROM python:3.11-slim as runner

WORKDIR /app

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    tzdata \
    && rm -rf /var/lib/apt/lists/*

ARG USER_ID=1000
ARG GROUP_ID=1000

# Crear usuario y grupo sin shell de comandos (/sbin/nologin)
RUN groupadd -g ${GROUP_ID} appuser && \
    useradd -r -u ${USER_ID} -g appuser -s /sbin/nologin appuser

COPY --from=builder /opt/venv /opt/venv
COPY app /app/app
COPY scripts /app/scripts

# Aplicar permisos de solo lectura al código fuente (read-only 550) y lectura/escritura únicamente a /app/data
RUN mkdir -p /app/data && \
    chown -R appuser:appuser /app && \
    chmod -R 550 /app/app /app/scripts && \
    chmod -R 770 /app/data

USER appuser:appuser

EXPOSE 8000

HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1


CMD ["granian", "--interface", "asgi", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

