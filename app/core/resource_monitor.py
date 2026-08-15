import os
import resource
from typing import Dict, Any
from app.core.logger import setup_logging
from app.core.config import settings

logger = setup_logging()

def get_container_resource_usage() -> Dict[str, Any]:
    """
    Obtiene las métricas de consumo de memoria RAM del proceso y del contenedor Linux (cgroups v1/v2).
    Genera advertencias automáticas en log si el consumo supera el 85% del límite configurado.
    """
    ram_usage_mb = 0.0
    ram_limit_mb = 0.0
    ram_percent = 0.0

    try:
        # Intentar leer cgroups v2 de Docker/Linux
        cgroup_mem_current = "/sys/fs/cgroup/memory.current"
        cgroup_mem_max = "/sys/fs/cgroup/memory.max"
        
        if os.path.exists(cgroup_mem_current) and os.path.exists(cgroup_mem_max):
            with open(cgroup_mem_current, "r") as f:
                ram_usage_bytes = int(f.read().strip())
            with open(cgroup_mem_max, "r") as f:
                max_str = f.read().strip()
                ram_limit_bytes = int(max_str) if max_str != "max" else 0
                
            ram_usage_mb = round(ram_usage_bytes / (1024 * 1024), 2)
            if ram_limit_bytes > 0:
                ram_limit_mb = round(ram_limit_bytes / (1024 * 1024), 2)
                ram_percent = round((ram_usage_bytes / ram_limit_bytes) * 100, 2)
    except Exception as err:
        logger.debug(f"Lectura de cgroups v2 no disponible, aplicando fallback de ru_maxrss: {err}")

    # Fallback usando resource.getrusage si cgroups no está disponible en la plataforma
    if ram_usage_mb == 0.0:
        max_rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        ram_usage_mb = round(max_rss_kb / 1024, 2)
    # Emitir alerta en log si el consumo supera el umbral crítico
    high_warning = ram_percent > settings.RAM_WARNING_THRESHOLD_PERCENT
    if high_warning:
        logger.warning(
            f"ALERTA DE RECURSOS: Consumo crítico de memoria RAM en contenedor ({ram_percent}% de {ram_limit_mb} MB asignados)."
        )

    return {
        "ram_usage_mb": ram_usage_mb,
        "ram_limit_mb": ram_limit_mb if ram_limit_mb > 0 else "Sin límite estricto",
        "ram_percent": ram_percent if ram_percent > 0 else None,
        "high_resource_warning": high_warning
    }
