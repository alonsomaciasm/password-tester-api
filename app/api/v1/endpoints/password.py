from fastapi import APIRouter, HTTPException, Path, Depends, Query
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
import os
from app.services.entropy import analyze_strength
from app.services.pwned_service import pwned_service
from app.services.passphrase_generator import generate_passphrase
from app.core.config import settings
from app.core.auth import verify_api_key, verify_admin_token
from scripts.build_index import run_update_pipeline

from app.services.download_manager import download_manager

router = APIRouter()

class StrengthRequest(BaseModel):
    length: int = Field(..., ge=1, le=256, description="Longitud total de la contraseña")
    has_lowercase: bool = True
    has_uppercase: bool = True
    has_digits: bool = True
    has_symbols: bool = False
    has_unicode: bool = False

    model_config = {
        "json_schema_extra": {
            "example": {
                "length": 16,
                "has_lowercase": True,
                "has_uppercase": True,
                "has_digits": True,
                "has_symbols": True,
                "has_unicode": False
            }
        }
    }

class StrengthResponse(BaseModel):
    length: int
    pool_size: int
    entropy_bits: float
    rating: str
    recommendations: List[str]

class PwnedResponse(BaseModel):
    prefix: str
    matches_count: int
    suffixes: Dict[str, int]

class PassphraseRequest(BaseModel):
    word_count: int = Field(4, ge=3, le=10, description="Número de palabras en la frase")
    language: str = Field("es", description="Idioma de las palabras ('es', 'en', 'fr', 'de', 'pt')")
    include_number: bool = Field(True, description="Si incluye un número al final")
    separator: str = Field("-", description="Separador entre palabras")

    model_config = {
        "json_schema_extra": {
            "example": {
                "word_count": 4,
                "language": "es",
                "include_number": True,
                "separator": "-"
            }
        }
    }


class PassphraseResponse(BaseModel):
    passphrase: str
    word_count: int
    language: str
    length: int
    entropy_bits: float
    rating: str

from app.core.resource_monitor import get_container_resource_usage

class StatsResponse(BaseModel):
    total_sharded_buckets: int
    search_engine: str
    require_api_key_auth: bool
    dictionary_url: str
    resource_usage: Optional[Dict[str, Any]] = None

class AdminReloadResponse(BaseModel):
    status: str
    message: str

class DownloadStatusResponse(BaseModel):
    status: str
    progress_percent: float
    downloaded_bytes: int
    total_bytes: int
    speed_mbps: float
    eta_seconds: float
    message: str
    error: Optional[str] = None

from app.core.logger import setup_logging

logger = setup_logging()

@router.post("/strength/assess", response_model=StrengthResponse, summary="Evaluar entropía y fortaleza (Privacy-Safe)", dependencies=[Depends(verify_api_key)])
def assess_strength(payload: StrengthRequest):
    result = analyze_strength(
        length=payload.length,
        has_lowercase=payload.has_lowercase,
        has_uppercase=payload.has_uppercase,
        has_digits=payload.has_digits,
        has_symbols=payload.has_symbols,
        has_unicode=payload.has_unicode
    )
    logger.info(f"Auditoría: Evaluación de fortaleza completada | Longitud: {payload.length} | Entropía: {result['entropy_bits']} bits | Clasificación: {result['rating']}")
    return result

@router.get("/pwned/range/{prefix}", response_model=PwnedResponse, summary="Consultar contraseñas filtradas por k-Anonymity", dependencies=[Depends(verify_api_key)])
def search_pwned_range(
    prefix: str = Path(..., min_length=5, max_length=5, description="Primeros 5 caracteres HEX del hash SHA-256/SHA-1")
):
    try:
        matches = pwned_service.search_prefix(prefix)
        logger.info(f"Auditoría k-Anonymity: Consulta realizada para prefijo '{prefix.upper()}' | Coincidencias: {len(matches)}")
        return {
            "prefix": prefix.upper(),
            "matches_count": len(matches),
            "suffixes": matches
        }
    except ValueError as e:
        logger.warning(f"Auditoría k-Anonymity: Consulta con prefijo inválido '{prefix}' - {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/generate/passphrase", response_model=PassphraseResponse, summary="Generar Frase de Contraseña Segura (NIST SP 800-63B)", dependencies=[Depends(verify_api_key)])
def generate_passphrase_endpoint(payload: PassphraseRequest):
    result = generate_passphrase(
        word_count=payload.word_count,
        language=payload.language,
        include_number=payload.include_number,
        separator=payload.separator
    )
    logger.info(f"Auditoría: Generación de passphrase completada | Idioma: {payload.language} | Palabras: {payload.word_count} | Entropía: {result['entropy_bits']} bits")
    return result

@router.get("/stats", response_model=StatsResponse, summary="Obtener estadísticas del sistema y motor de búsqueda")
def get_system_stats():
    bucket_files = [f for f in os.listdir(settings.INDEX_DIR) if f.endswith(".txt")] if os.path.exists(settings.INDEX_DIR) else []
    return {
        "total_sharded_buckets": len(bucket_files),
        "search_engine": settings.SEARCH_ENGINE,
        "require_api_key_auth": settings.REQUIRE_API_KEY,
        "dictionary_url": settings.DICTIONARY_URL,
        "resource_usage": get_container_resource_usage()
    }

@router.get("/admin/download-status", response_model=DownloadStatusResponse, summary="Consultar estado y progreso de la descarga/indización en tiempo real", dependencies=[Depends(verify_admin_token)])
def get_download_status():
    return download_manager.get_status()

@router.post("/admin/reload-dictionary", status_code=202, response_model=AdminReloadResponse, summary="Iniciar recarga e indización de diccionario en segundo plano (Requiere X-Admin-Token)", dependencies=[Depends(verify_admin_token)])
def reload_dictionary_admin():
    logger.info("Auditoría Admin: Solicitud de recarga de diccionario recibida.")
    started = download_manager.start_download_and_indexing(force_download=True)
    if not started:
        logger.warning("Auditoría Admin: Intento de recarga de diccionario cuando ya existe un proceso activo.")
        return {
            "status": "already_running",
            "message": "Ya existe un proceso de descarga o indización en curso. Consulta GET /admin/download-status para ver el avance."
        }
    logger.info("Auditoría Admin: Proceso de recarga de diccionario e indización lanzado exitosamente en segundo plano.")
    return {
        "status": "accepted",
        "message": "Proceso de descarga e indización iniciado en segundo plano. Consulta el avance en GET /admin/download-status."
    }

from fastapi.responses import Response
from app.services.report_generator import generate_admin_pdf_report

@router.get("/admin/export-pdf-report", summary="Exportar reporte ejecutivo en PDF (Requiere X-Admin-Token)", dependencies=[Depends(verify_admin_token)])
def export_pdf_report():
    if not getattr(settings, "ENABLE_PDF_EXPORTS", True):
        raise HTTPException(status_code=403, detail="La exportación de reportes en PDF se encuentra deshabilitada en la configuración (ENABLE_PDF_EXPORTS=false).")

    bucket_files = [f for f in os.listdir(settings.INDEX_DIR) if f.endswith(".txt")] if os.path.exists(settings.INDEX_DIR) else []
    stats_data = {
        "project_name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "search_engine": settings.SEARCH_ENGINE,
        "storage_format": getattr(settings, "STORAGE_FORMAT", "text"),
        "filter_engine": getattr(settings, "FILTER_ENGINE", "bloom"),
        "log_engine": getattr(settings, "LOG_ENGINE", "structlog"),
        "require_api_key_auth": settings.REQUIRE_API_KEY,
        "total_sharded_buckets": len(bucket_files)
    }

    pdf_bytes = generate_admin_pdf_report(stats_data)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=password_tester_api_report.pdf"}
    )
