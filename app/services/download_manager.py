import os
import time
import threading
import urllib.request
import urllib.error
from typing import Dict, Any, Optional
from app.core.config import settings
from app.core.logger import setup_logging

logger = setup_logging()

class DownloadManager:
    """
    Gestor de descargas de diccionarios de gran volumen (Gigabytes) en segundo plano.
    Soporta lectura por fragmentos (chunked streaming), reanudación HTTP Range y reporte de estado.
    """
    def __init__(self):
        self._lock = threading.Lock()
        self._status = {
            "status": "IDLE",
            "progress_percent": 0.0,
            "downloaded_bytes": 0,
            "total_bytes": 0,
            "speed_mbps": 0.0,
            "eta_seconds": 0.0,
            "message": "Sin operaciones activas.",
            "error": None
        }

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._status)

    def _update_status(self, **kwargs):
        with self._lock:
            self._status.update(kwargs)

    def start_download_and_indexing(self, force_download: bool = False):
        """
        Inicia el proceso en un hilo separado de segundo plano si no hay otra descarga en curso.
        """
        with self._lock:
            if self._status["status"] in ["DOWNLOADING", "INDEXING"]:
                logger.warning("Ya existe un proceso de descarga o indización en curso.")
                return False

        thread = threading.Thread(
            target=self._worker,
            args=(force_download,),
            daemon=True
        )
        thread.start()
        return True

    def _worker(self, force_download: bool):
        raw_path = settings.RAW_FILE
        url = settings.DICTIONARY_URL
        os.makedirs(settings.DATA_DIR, exist_ok=True)
        os.makedirs(settings.INDEX_DIR, exist_ok=True)

        try:
            # 1. Comprobar si el archivo ya existe y no se fuerza descarga
            if os.path.exists(raw_path) and not force_download:
                file_size = os.path.getsize(raw_path)
                self._update_status(
                    status="INDEXING",
                    progress_percent=50.0,
                    downloaded_bytes=file_size,
                    total_bytes=file_size,
                    message="Diccionario en disco encontrado. Iniciando indización..."
                )
            else:
                if force_download and os.path.exists(raw_path):
                    os.remove(raw_path)
                # 2. Iniciar Descarga por Fragmentos (Streaming Chunked)
                self._update_status(
                    status="DOWNLOADING",
                    progress_percent=0.0,
                    downloaded_bytes=0,
                    total_bytes=0,
                    message="Conectando con el servidor remoto..."
                )
                self._download_chunked(url, raw_path)

            # 3. Iniciar Indización por k-Anonymity (Prefix Sharding)
            self._update_status(
                status="INDEXING",
                progress_percent=90.0,
                message="Construyendo índice de prefijos de k-Anonymity y Filtro de Bloom..."
            )

            # Importar e invocar la indización
            from scripts.build_index import process_and_index
            process_and_index()

            # 4. Finalización Exitosa
            self._update_status(
                status="COMPLETED",
                progress_percent=100.0,
                speed_mbps=0.0,
                eta_seconds=0.0,
                message="Descarga e indización completadas exitosamente.",
                error=None
            )
            logger.info("Proceso de descarga e indización finalizado exitosamente.")

        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error durante el proceso de descarga/indización: {error_msg}")
            self._update_status(
                status="FAILED",
                message="El proceso falló debido a un error.",
                error=error_msg
            )

    def _download_chunked(self, url: str, target_path: str):
        existing_bytes = 0
        req = urllib.request.Request(url)

        # Soporte para Reanudación HTTP Range si ya existen datos parciales
        if os.path.exists(target_path):
            existing_bytes = os.path.getsize(target_path)
            req.add_header("Range", f"bytes={existing_bytes}-")

        try:
            with urllib.request.urlopen(req, timeout=30) as response:  # nosec B310
                headers = response.info()
                content_range = headers.get("Content-Range")
                content_length = headers.get("Content-Length")

                if content_range:
                    # Servidor aceptó Range: bytes=X-Y/TOTAL
                    total_bytes = int(content_range.split("/")[-1])
                    mode = "ab"
                elif existing_bytes > 0 and response.status == 200:
                    # El servidor no soportó Range, reiniciar desde el principio
                    existing_bytes = 0
                    total_bytes = int(content_length) if content_length else 0
                    mode = "wb"
                else:
                    total_bytes = int(content_length) if content_length else 0
                    mode = "wb"

                downloaded = existing_bytes
                start_time = time.time()
                chunk_size = settings.DOWNLOAD_CHUNK_SIZE_MB * 1024 * 1024  # Chunk configurable desde settings / .env

                with open(target_path, mode) as out_file:
                    while True:
                        chunk_start = time.time()
                        chunk = response.read(chunk_size)
                        if not chunk:
                            break

                        out_file.write(chunk)
                        downloaded += len(chunk)
                        
                        elapsed = max(time.time() - start_time, 0.001)
                        speed = ((downloaded - existing_bytes) / elapsed) / (1024 * 1024)  # MB/s
                        percent = (downloaded / total_bytes * 100.0) if total_bytes > 0 else 0.0
                        remaining_bytes = max(total_bytes - downloaded, 0)
                        eta = (remaining_bytes / (speed * 1024 * 1024)) if speed > 0 else 0.0

                        self._update_status(
                            progress_percent=round(percent, 2),
                            downloaded_bytes=downloaded,
                            total_bytes=total_bytes,
                            speed_mbps=round(speed, 2),
                            eta_seconds=round(eta, 1),
                            message=f"Descargando: {round(percent, 1)}% | {round(speed, 2)} MB/s"
                        )
        except urllib.error.HTTPError as e:
            if e.code == 416:
                # Range Not Satisfiable: El archivo ya está descargado completamente
                logger.info("El archivo ya está completamente descargado (HTTP 416 Range Not Satisfiable).")
            else:
                raise e

download_manager = DownloadManager()
