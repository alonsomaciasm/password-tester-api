import os
import mmap
import pickle  # nosec B403
from typing import Dict, Optional
from app.core.config import settings

LINE_LENGTH = 76

from functools import lru_cache

class PwnedService:
    def __init__(self, index_dir: Optional[str] = None):
        self.index_dir = index_dir or settings.INDEX_DIR
        self.bloom_filter = None
        self.cuckoo_filter = None
        self._load_filters()
        self._lru_cache = lru_cache(maxsize=settings.L1_CACHE_MAXSIZE)(self._uncached_search_prefix)

    def _load_filters(self):
        import hashlib
        # 1. Cargar Bloom Filter
        bloom_path = os.path.join(settings.DATA_DIR, "bloom_filter.pkl")
        checksum_path = bloom_path + ".sha256"
        
        if settings.USE_BLOOM_FILTER and os.path.exists(bloom_path):
            try:
                with open(bloom_path, "rb") as f:
                    data = f.read()

                if os.path.exists(checksum_path):
                    with open(checksum_path, "r", encoding="utf-8") as cs_f:
                        expected_hash = cs_f.read().strip()
                    if hashlib.sha256(data).hexdigest() != expected_hash:
                        self.bloom_filter = None
                    else:
                        self.bloom_filter = pickle.loads(data)  # nosec B301
                else:
                    self.bloom_filter = pickle.loads(data)
            except Exception:
                self.bloom_filter = None

        # 2. Cargar Cuckoo Filter
        cuckoo_path = os.path.join(settings.DATA_DIR, "cuckoo_filter.pkl")
        if os.path.exists(cuckoo_path):
            try:
                with open(cuckoo_path, "rb") as f:
                    self.cuckoo_filter = pickle.load(f)
            except Exception:
                self.cuckoo_filter = None

    def search_prefix(self, prefix: str) -> Dict[str, int]:
        if settings.USE_L1_CACHE:
            return self._lru_cache(prefix.upper())
        return self._uncached_search_prefix(prefix.upper())

    def _uncached_search_prefix(self, prefix: str) -> Dict[str, int]:
        prefix = prefix.upper()
        if len(prefix) != 5 or not all(c in "0123456789ABCDEF" for c in prefix):
            raise ValueError("El prefijo debe contener exactamente 5 caracteres hexadecimales.")

        # 1. Verificación in-memory según FILTER_ENGINE ("cuckoo" o "bloom")
        filter_engine = getattr(settings, "FILTER_ENGINE", "bloom").lower()
        if filter_engine == "cuckoo" and self.cuckoo_filter is not None:
            if not self.cuckoo_filter.contains(prefix):
                return {}
        elif settings.USE_BLOOM_FILTER and self.bloom_filter is not None:
            if prefix not in self.bloom_filter:
                return {}

        storage_format = getattr(settings, "STORAGE_FORMAT", "text").lower()
        if storage_format == "msgpack":
            return self._search_msgpack(prefix)

        engine = settings.SEARCH_ENGINE.lower()
        if engine == "binary_mmap":
            return self._search_binary_mmap(prefix)
        else:
            return self._search_linear_text(prefix)

    def _search_msgpack(self, prefix: str) -> Dict[str, int]:
        import msgpack
        bucket = prefix[:2]
        file_path = os.path.join(self.index_dir, f"{bucket}.msgpack")

        if not os.path.exists(file_path):
            return {}

        results = {}
        try:
            with open(file_path, "rb") as f:
                records = msgpack.unpackb(f.read(), raw=False)
                for entry in records:
                    if entry.startswith(prefix):
                        full_hash, count_str = entry.split(":", 1)
                        results[full_hash[5:]] = int(count_str)
        except Exception:
            return {}

        return results

    def _search_binary_mmap(self, prefix: str) -> Dict[str, int]:
        bucket = prefix[:2]
        file_path = os.path.join(self.index_dir, f"{bucket}.txt")

        if not os.path.exists(file_path):
            return {}

        results = {}
        with open(file_path, "r+b") as f:
            if os.path.getsize(file_path) < LINE_LENGTH:
                return {}

            with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
                total_records = len(mm) // LINE_LENGTH

                low = 0
                high = total_records - 1
                first_match_idx = -1

                while low <= high:
                    mid = (low + high) // 2
                    offset = mid * LINE_LENGTH
                    current_prefix = mm[offset:offset+5].decode("ascii")

                    if current_prefix < prefix:
                        low = mid + 1
                    elif current_prefix > prefix:
                        high = mid - 1
                    else:
                        first_match_idx = mid
                        high = mid - 1

                if first_match_idx == -1:
                    return {}

                curr_idx = first_match_idx
                while curr_idx < total_records:
                    offset = curr_idx * LINE_LENGTH
                    current_prefix = mm[offset:offset+5].decode("ascii")
                    
                    if current_prefix != prefix:
                        break

                    try:
                        line = mm[offset:offset + LINE_LENGTH - 1].decode("ascii")
                        if ":" in line:
                            full_hash, count_str = line.split(":", 1)
                            suffix = full_hash[5:]
                            results[suffix] = int(count_str)
                    except (UnicodeDecodeError, ValueError):
                        continue
                    curr_idx += 1

        return results

    def _search_linear_text(self, prefix: str) -> Dict[str, int]:
        bucket = prefix[:2]
        file_path = os.path.join(self.index_dir, f"{bucket}.txt")

        if not os.path.exists(file_path):
            return {}

        results = {}
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or ":" not in line:
                    continue
                full_hash, count_str = line.split(":", 1)
                if full_hash.startswith(prefix):
                    suffix = full_hash[5:]
                    results[suffix] = int(count_str)

        return results

pwned_service = PwnedService()
