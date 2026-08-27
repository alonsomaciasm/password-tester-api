import os
import time
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "Password Strength & Pwned Checker API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # URL del diccionario de contraseñas expuestas
    DICTIONARY_URL: str = "https://raw.githubusercontent.com/danielmiessler/SecLists/master/Passwords/Common-Credentials/10k-most-common.txt"
    
    # Configuración de Rate Limiting
    RATE_LIMIT_DEFAULT: str = "100/minute"
    
    # Configuración de Tarea Programada (Cron)
    CRON_UPDATE_DAY: str = "1"
    CRON_UPDATE_HOUR: int = 3
    CRON_UPDATE_MINUTE: int = 0
    
    # Motor de Búsqueda para k-Anonymity ("binary_mmap" [ultra-rápido O(log N)] o "linear_text" [estándar O(N)])
    SEARCH_ENGINE: str = "binary_mmap"
    USE_BLOOM_FILTER: bool = True
    # Feature Flags para Tecnologías Avanzadas en Python (Control de Fallback)
    USE_L1_CACHE: bool = True
    L1_CACHE_MAXSIZE: int = 4096
    FILTER_ENGINE: str = "bloom"  # "bloom" (pybloom-live) o "cuckoo" (cuckoo-filter)
    STORAGE_FORMAT: str = "text"   # "text" (.txt) o "msgpack" (.msgpack)
    LOG_ENGINE: str = "structlog" # "structlog" o "loguru"
    ENABLE_PDF_EXPORTS: bool = True

    # Modo Híbrido de Autenticación por API Key
    REQUIRE_API_KEY: bool = False
    API_KEY_SECRET: str = "secret-client-api-key-12345"
    ADMIN_TOKEN_SECRET: str = "secret-admin-token-67890"
    
    # Configuración de Zona Horaria (Docker / Host)
    TZ: str = "America/Mexico_City"
    
    # Parámetros Operativos y de Rendimiento Extraíbles a .env
    RAM_WARNING_THRESHOLD_PERCENT: float = 85.0
    PWNED_PREFIX_LENGTH: int = 5
    PASSPHRASE_DEFAULT_WORD_COUNT: int = 4
    PASSPHRASE_DEFAULT_LANG: str = "es"
    DOWNLOAD_CHUNK_SIZE_MB: int = 1

    # Configuración de Orígenes CORS permitidos
    CORS_ORIGINS: list = ["*"]
    
    # Ruta del índice de prefijos de k-Anonymity
    DATA_DIR: str = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
    INDEX_DIR: str = os.path.join(DATA_DIR, "index")
    RAW_FILE: str = os.path.join(DATA_DIR, "passwords_raw.txt")
    
    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env", extra="ignore")

settings = Settings()

# Aplicar la zona horaria a nivel de sistema si el SO lo soporta
os.environ["TZ"] = settings.TZ
if hasattr(time, "tzset"):
    time.tzset()
