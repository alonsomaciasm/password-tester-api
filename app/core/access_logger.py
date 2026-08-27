import time
import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
from app.core.logger import setup_logging

logger = setup_logging()

class AccessLogMiddleware(BaseHTTPMiddleware):
    """
    Middleware para registrar un log de acceso por cada petición HTTP procesada.
    Registra únicamente métricas de auditoría seguras (Request ID, Método, Ruta genérica, Status, Tiempo de Respuesta e IP),
    garantizando que JAMÁS se registren cuerpos de petición (payloads) ni contraseñas plano.
    """
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id

        response = await call_next(request)
        process_time_ms = round((time.time() - start_time) * 1000, 2)
        
        client_ip = request.client.host if request.client else "unknown"
        response.headers["X-Request-ID"] = request_id
        
        # Registrar log de acceso limpio y seguro con Request ID
        logger.info(
            f"[{request_id[:8]}] HTTP {request.method} {request.url.path} | Status: {response.status_code} | "
            f"Duration: {process_time_ms}ms | IP: {client_ip}"
        )
        
        return response

