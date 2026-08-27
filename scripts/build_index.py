#!/usr/bin/env python3
import os
import hashlib
import urllib.request  # nosec B310
import pickle  # nosec B403
from collections import defaultdict
from pybloom_live import BloomFilter
from app.core.config import settings

BLOOM_FILTER_FILE = os.path.join(settings.DATA_DIR, "bloom_filter.pkl")

def ensure_directories():
    os.makedirs(settings.DATA_DIR, exist_ok=True)
    os.makedirs(settings.INDEX_DIR, exist_ok=True)

def download_dictionary(force: bool = False):
    if os.path.exists(settings.RAW_FILE) and not force:
        print(f"[+] Diccionario en texto plano ya existe en el volumen persistente: {settings.RAW_FILE}")
        return
    print(f"[*] Descargando/Actualizando diccionario desde {settings.DICTIONARY_URL} hacia volumen persistente...")
    urllib.request.urlretrieve(settings.DICTIONARY_URL, settings.RAW_FILE)  # nosec B310
    print(f"[+] Descarga completada: {settings.RAW_FILE}")


def process_and_index():
    print("[*] Procesando diccionario e indexando por k-Anonymity (Prefix Sharding)...")
    
    hash_counts = defaultdict(int)

    with open(settings.RAW_FILE, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            pwd = line.strip()
            if not pwd:
                continue
            
            sha256_hash = hashlib.sha256(pwd.encode("utf-8")).hexdigest().upper()
            hash_counts[sha256_hash] += 1

    total_processed = len(hash_counts)
    print(f"[+] Procesadas {total_processed} contraseñas únicas. Construyendo Filtro de Bloom y archivos de índice...")

    # 1. Construir Filtro de Bloom y Cuckoo Filter en memoria
    bloom = BloomFilter(capacity=max(total_processed, 1000), error_rate=0.001)
    
    from cuckoo_filter import CuckooFilter
    cuckoo = CuckooFilter(table_size=max(total_processed, 1000), bucket_size=4, fingerprint_size=2)

    buckets = defaultdict(list)
    for sha256_hash, count in hash_counts.items():
        prefix = sha256_hash[:5]
        suffix = sha256_hash[5:]
        bucket_key = prefix[:2]
        
        # Agregar el prefijo a los filtros
        bloom.add(prefix)
        try:
            cuckoo.insert(prefix)
        except Exception:
            pass
        
        entry = f"{prefix}{suffix}:{count:010d}"
        buckets[bucket_key].append(entry)

    # Guardar Filtro de Bloom serializado y su firma SHA-256 en disco host
    bloom_bytes = pickle.dumps(bloom)
    with open(BLOOM_FILTER_FILE, "wb") as bf_out:
        bf_out.write(bloom_bytes)
    
    sha256_checksum = hashlib.sha256(bloom_bytes).hexdigest()
    with open(BLOOM_FILTER_FILE + ".sha256", "w") as cs_out:
        cs_out.write(sha256_checksum)

    # Guardar Cuckoo Filter en disco host
    cuckoo_file = os.path.join(settings.DATA_DIR, "cuckoo_filter.pkl")
    with open(cuckoo_file, "wb") as cf_out:
        pickle.dump(cuckoo, cf_out)
        
    print(f"[+] Filtros in-memory (Bloom y Cuckoo) serializados y firmados en: {settings.DATA_DIR}")

    # Limpiar índices anteriores
    for f in os.listdir(settings.INDEX_DIR):
        if f.endswith(".txt") or f.endswith(".msgpack"):
            os.remove(os.path.join(settings.INDEX_DIR, f))

    import msgpack

    for bucket_key, lines in buckets.items():
        lines.sort()
        # 1. Guardar en formato plano .txt
        txt_path = os.path.join(settings.INDEX_DIR, f"{bucket_key}.txt")
        with open(txt_path, "w", encoding="utf-8") as out:
            for line in lines:
                out.write(line + "\n")

        # 2. Guardar en formato binario MessagePack .msgpack
        msgpack_path = os.path.join(settings.INDEX_DIR, f"{bucket_key}.msgpack")
        with open(msgpack_path, "wb") as out:
            out.write(msgpack.packb(lines))

    print(f"[+] Indización completada exitosamente. Archivos (.txt y .msgpack) ordenados e índice en RAM generado.")

def run_update_pipeline(force_download: bool = False):
    ensure_directories()
    download_dictionary(force=force_download)
    process_and_index()

if __name__ == "__main__":
    run_update_pipeline()
