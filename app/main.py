from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from prometheus_fastapi_instrumentator import Instrumentator

from app.core.config import settings
from app.core.security_headers import SecurityHeadersMiddleware
from app.core.access_logger import AccessLogMiddleware
from app.core.scheduler import start_scheduler
from app.core.logger import setup_logging
from app.core.error_handlers import (
    http_exception_handler,
    validation_exception_handler,
    rate_limit_exception_handler,
    unhandled_exception_handler
)
from app.api.v1.router import api_router
from scripts.build_index import run_update_pipeline

import os
from app.services.download_manager import download_manager

logger = setup_logging()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Iniciando Password Tester API...")
    
    # Comprobar si existen índices en el directorio de índices
    index_exists = os.path.exists(settings.INDEX_DIR) and any(f.endswith(".txt") for f in os.listdir(settings.INDEX_DIR))
    
    if not index_exists:
        logger.warning("No se encontraron índices de contraseñas. Iniciando descarga e indización inicial en segundo plano...")
        download_manager.start_download_and_indexing(force_download=False)
    else:
        logger.info("Índice de prefijos de contraseñas detectado en disco. API lista.")

    start_scheduler()
    logger.info("Inicialización y scheduler completados.")
    yield
    logger.info("Apagando Password Tester API...")

limiter = Limiter(key_func=get_remote_address, default_limits=[settings.RATE_LIMIT_DEFAULT])

from fastapi.responses import ORJSONResponse

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    description="API de alta velocidad diseñada desde la privacidad (k-Anonymity) para probar la viabilidad y exposición de contraseñas.",
    default_response_class=ORJSONResponse,
    lifespan=lifespan
)

app.state.limiter = limiter

# Exponer métricas de Prometheus (/metrics)
Instrumentator().instrument(app).expose(app)

# Registrar Handlers Profesionales de Errores
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(RateLimitExceeded, rate_limit_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

# Middlewares de Auditoría de Acceso y Seguridad OWASP
app.add_middleware(AccessLogMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

from fastapi.middleware.gzip import GZipMiddleware

# Configurar CORS dinámico desde settings
app.add_middleware(CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "X-API-Key", "X-Admin-Token"],
)

# Compresión Gzip para respuestas > 1KB
app.add_middleware(GZipMiddleware, minimum_size=1000)

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app.include_router(api_router, prefix=settings.API_V1_STR)

# Servir estáticos y Dashboard Web Interactivo
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/", include_in_schema=False)
@app.get("/dashboard", include_in_schema=False)
async def serve_dashboard():
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Password Tester API", "version": settings.VERSION}

@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok", "version": settings.VERSION}
