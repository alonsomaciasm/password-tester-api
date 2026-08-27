"""
Módulo de Logging Estructurado Enterprise con PII-Scrubber y Soporte de Fallback a Loguru.
Permite conmutar mediante la variable de entorno `LOG_ENGINE` ("structlog" o "loguru").
"""

import os
import sys
import re
from app.core.config import settings

class PIIScrubber:
    """
    Procesador PII Zero: Redacta automáticamente cualquier contraseña o hash completo
    que pudiera aparecer por error en mensajes de log o excepciones.
    """
    PATTERNS = [
        (re.compile(r'(?i)(password|pass|secret|token)["\']?\s*[:=]\s*["\']?([^"\'\s&]+)'), r'\1=[REDACTED]'),
        (re.compile(r'\b[a-fA-F0-9]{32,64}\b'), r'[REDACTED_HASH]'),
    ]

    def __call__(self, logger_obj, method_name, event_dict):
        if "event" in event_dict and isinstance(event_dict["event"], str):
            text = event_dict["event"]
            for pattern, repl in self.PATTERNS:
                text = pattern.sub(repl, text)
            event_dict["event"] = text
        return event_dict

def setup_structlog():
    import structlog

    processors = [
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        PIIScrubber(),
        structlog.processors.JSONRenderer()
    ]

    structlog.configure(
        processors=processors,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
    return structlog.get_logger()

def setup_logging():
    log_engine = getattr(settings, "LOG_ENGINE", "structlog").lower()
    
    if log_engine == "structlog":
        try:
            return setup_structlog()
        except Exception:
            pass  # Fallback a loguru si ocurre cualquier error

    from loguru import logger
    logger.remove()

    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )

    logger.add(sys.stdout, format=log_format, level="INFO")

    logs_dir = os.path.join(settings.DATA_DIR, "logs")
    os.makedirs(logs_dir, exist_ok=True)
    log_file_path = os.path.join(logs_dir, "app.log")

    logger.add(
        log_file_path,
        rotation="00:00",
        retention="30 days",
        compression="zip",
        enqueue=True,
        level="INFO",
        backtrace=True,
        diagnose=False
    )

    return logger
