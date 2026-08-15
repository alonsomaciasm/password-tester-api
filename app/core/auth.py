from fastapi import Security, HTTPException, status
from fastapi.security.api_key import APIKeyHeader
from app.core.config import settings

from app.core.logger import setup_logging

logger = setup_logging()

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
admin_token_header = APIKeyHeader(name="X-Admin-Token", auto_error=False)

def verify_api_key(api_key: str = Security(api_key_header)):
    """
    Verifica la API Key enviada en la cabecera X-API-Key si REQUIRE_API_KEY=True en la configuración.
    """
    if settings.REQUIRE_API_KEY:
        if not api_key or api_key != settings.API_KEY_SECRET:
            logger.warning("Intento de acceso denegado: X-API-Key inválida o no proporcionada.")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="API Key inválida o no proporcionada en la cabecera 'X-API-Key'."
            )
    return api_key

def verify_admin_token(admin_token: str = Security(admin_token_header)):
    """
    Verifica estrictamente el Token de Administrador en la cabecera X-Admin-Token.
    """
    if not admin_token or admin_token != settings.ADMIN_TOKEN_SECRET:
        logger.warning("Intento de acción administrativa denegado: X-Admin-Token inválido o no proporcionado.")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token de administrador no válido o no proporcionado en la cabecera 'X-Admin-Token'."
        )
    return admin_token
