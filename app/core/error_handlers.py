from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from slowapi.errors import RateLimitExceeded
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.core.logger import setup_logging

logger = setup_logging()

def create_error_response(
    status_code: int,
    error_code: str,
    message: str,
    details: list = None
) -> JSONResponse:
    """
    Estructura estándar uniforme para todos los errores de la API.
    """
    payload = {
        "status": "error",
        "code": status_code,
        "error_code": error_code,
        "message": message,
        "details": details or []
    }
    return JSONResponse(status_code=status_code, content=payload)

async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    req_id = getattr(request.state, "request_id", "unknown")
    logger.warning(f"[{req_id[:8]}] HTTP {exc.status_code} on {request.url.path}: {exc.detail}")
    
    error_code_map = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "RESOURCE_NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        409: "CONFLICT",
        422: "UNPROCESSABLE_ENTITY",
        429: "RATE_LIMIT_EXCEEDED",
        500: "INTERNAL_SERVER_ERROR",
        503: "SERVICE_UNAVAILABLE"
    }
    error_code = error_code_map.get(exc.status_code, "HTTP_ERROR")
    
    response = create_error_response(
        status_code=exc.status_code,
        error_code=error_code,
        message=str(exc.detail)
    )
    response.headers["X-Request-ID"] = req_id
    return response

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    req_id = getattr(request.state, "request_id", "unknown")
    logger.warning(f"[{req_id[:8]}] Validation error on {request.url.path}: {exc.errors()}")
    details = []
    for error in exc.errors():
        field = " -> ".join([str(loc) for loc in error.get("loc", [])])
        details.append({
            "field": field,
            "issue": error.get("msg")
        })
    response = create_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        error_code="VALIDATION_ERROR",
        message="La petición contiene parámetros no válidos o mal formateados.",
        details=details
    )
    response.headers["X-Request-ID"] = req_id
    return response

async def rate_limit_exception_handler(request: Request, exc: RateLimitExceeded):
    req_id = getattr(request.state, "request_id", "unknown")
    client_ip = request.client.host if request.client else "unknown"
    logger.warning(f"[{req_id[:8]}] Rate limit exceeded for IP {client_ip} on {request.url.path}")
    response = create_error_response(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        error_code="RATE_LIMIT_EXCEEDED",
        message="Has superado el límite de peticiones permitido. Por favor, reintenta más tarde."
    )
    response.headers["X-Request-ID"] = req_id
    return response

async def unhandled_exception_handler(request: Request, exc: Exception):
    req_id = getattr(request.state, "request_id", "unknown")
    logger.error(f"[{req_id[:8]}] Unhandled exception on {request.url.path}: {str(exc)}")
    response = create_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code="INTERNAL_SERVER_ERROR",
        message="Ocurrió un error interno inesperado en el servidor."
    )
    response.headers["X-Request-ID"] = req_id
    return response
