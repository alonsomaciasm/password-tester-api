import os
import sys
from logging.handlers import TimedRotatingFileHandler
from loguru import logger
from app.core.config import settings

def setup_logging():
    # Remover handler por defecto de loguru
    logger.remove()

    # Formato uniforme para consola y archivos
    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )

    # 1. Salida a Consola (stdout)
    logger.add(sys.stdout, format=log_format, level="INFO")

    # 2. Archivo de Log Rotativo Diario
    logs_dir = os.path.join(settings.DATA_DIR, "logs")
    os.makedirs(logs_dir, exist_ok=True)
    log_file_path = os.path.join(logs_dir, "app.log")

    logger.add(
        log_file_path,
        rotation="00:00",        # Rotar a medianoche todos los días
        retention="30 days",     # Conservar logs de los últimos 30 días
        compression="zip",       # Comprimir logs antiguos en .zip
        enqueue=True,            # Async / Thread-safe logging
        level="INFO",
        backtrace=True,
        diagnose=False           # diagnose=False para no exponer datos sensibles en tracebacks
    )

    return logger
