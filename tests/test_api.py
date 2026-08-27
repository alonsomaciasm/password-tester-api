from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_prometheus_metrics_endpoint():
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "http_requests_total" in response.text or "http_request_duration_seconds" in response.text

def test_passphrase_multilanguage():
    for lang in ["es", "en", "fr", "de", "pt"]:
        payload = {"word_count": 4, "language": lang, "include_number": True, "separator": "-"}
        response = client.post("/api/v1/generate/passphrase", json=payload)
        assert response.status_code == 200
        assert response.json()["language"] == lang

def test_assess_strength():
    payload = {
        "length": 16,
        "has_lowercase": True,
        "has_uppercase": True,
        "has_digits": True,
        "has_symbols": True,
        "has_unicode": False
    }
    response = client.post("/api/v1/strength/assess", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["length"] == 16
    assert data["entropy_bits"] > 80

def test_binary_mmap_search_engine_with_bloom():
    settings.SEARCH_ENGINE = "binary_mmap"
    settings.USE_BLOOM_FILTER = True
    response = client.get("/api/v1/pwned/range/21BD1")
    assert response.status_code == 200
    assert response.json()["prefix"] == "21BD1"

def test_linear_text_search_engine():
    settings.SEARCH_ENGINE = "linear_text"
    response = client.get("/api/v1/pwned/range/21BD1")
    assert response.status_code == 200
    assert response.json()["prefix"] == "21BD1"

def test_hybrid_api_key_auth():
    settings.REQUIRE_API_KEY = False
    res_public = client.get("/api/v1/pwned/range/21BD1")
    assert res_public.status_code == 200

    settings.REQUIRE_API_KEY = True
    res_unauth = client.get("/api/v1/pwned/range/21BD1")
    assert res_unauth.status_code == 401

    res_auth = client.get("/api/v1/pwned/range/21BD1", headers={"X-API-Key": settings.API_KEY_SECRET})
    assert res_auth.status_code == 200

    settings.REQUIRE_API_KEY = False

def test_admin_reload_endpoint():
    res_forbidden = client.post("/api/v1/admin/reload-dictionary")
    assert res_forbidden.status_code == 403

    res_ok = client.post("/api/v1/admin/reload-dictionary", headers={"X-Admin-Token": settings.ADMIN_TOKEN_SECRET})
    assert res_ok.status_code == 202
    assert res_ok.json()["status"] in ["accepted", "already_running"]

def test_download_status_endpoint():
    res_forbidden = client.get("/api/v1/admin/download-status")
    assert res_forbidden.status_code == 403

    res_ok = client.get("/api/v1/admin/download-status", headers={"X-Admin-Token": settings.ADMIN_TOKEN_SECRET})
    assert res_ok.status_code == 200
    data = res_ok.json()
    assert "status" in data
    assert "progress_percent" in data
    assert "downloaded_bytes" in data

def test_request_id_tracing():
    response = client.get("/health", headers={"X-Request-ID": "test-req-12345"})
    assert response.status_code == 200
    assert response.headers.get("X-Request-ID") == "test-req-12345"

def test_l1_cache_hit_and_fallback():
    from app.services.pwned_service import pwned_service
    
    # 1. Probar con USE_L1_CACHE = True
    settings.USE_L1_CACHE = True
    res1 = client.get("/api/v1/pwned/range/21BD1")
    assert res1.status_code == 200
    cache_info1 = pwned_service._lru_cache.cache_info()
    
    res2 = client.get("/api/v1/pwned/range/21BD1")
    assert res2.status_code == 200
    cache_info2 = pwned_service._lru_cache.cache_info()
    assert cache_info2.hits > cache_info1.hits  # Verificar HIT en caché L1

    # 2. Probar Fallback con USE_L1_CACHE = False
    settings.USE_L1_CACHE = False
    res_fallback = client.get("/api/v1/pwned/range/21BD1")
    assert res_fallback.status_code == 200
    
    # Restaurar por defecto
    settings.USE_L1_CACHE = True

def test_structlog_pii_scrubber_and_fallback():
    from app.core.logger import PIIScrubber, setup_logging
    
    # 1. Probar PII Scrubber
    scrubber = PIIScrubber()
    event_dict = {"event": "Usuario con password='secret123' e hash 21bd10018a45c4d121bd10018a45c4d121bd1001"}
    cleaned = scrubber(None, "info", event_dict)
    assert "[REDACTED]" in cleaned["event"]
    assert "[REDACTED_HASH]" in cleaned["event"]
    assert "secret123" not in cleaned["event"]

    # 2. Probar fallback con LOG_ENGINE = "loguru"
    settings.LOG_ENGINE = "loguru"
    logger_loguru = setup_logging()
    assert logger_loguru is not None

    # 3. Probar con LOG_ENGINE = "structlog"
    settings.LOG_ENGINE = "structlog"
    logger_structlog = setup_logging()
    assert logger_structlog is not None

def test_cuckoo_filter_and_fallback():
    # 1. Probar con FILTER_ENGINE = "cuckoo"
    settings.FILTER_ENGINE = "cuckoo"
    res_cuckoo = client.get("/api/v1/pwned/range/21BD1")
    assert res_cuckoo.status_code == 200
    assert res_cuckoo.json()["prefix"] == "21BD1"

    # 2. Probar con FILTER_ENGINE = "bloom" (Fallback)
    settings.FILTER_ENGINE = "bloom"
    res_bloom = client.get("/api/v1/pwned/range/21BD1")
    assert res_bloom.status_code == 200
    assert res_bloom.json()["prefix"] == "21BD1"

def test_msgpack_storage_and_fallback():
    # 1. Probar con STORAGE_FORMAT = "msgpack"
    settings.STORAGE_FORMAT = "msgpack"
    res_msgpack = client.get("/api/v1/pwned/range/21BD1")
    assert res_msgpack.status_code == 200
    assert res_msgpack.json()["prefix"] == "21BD1"

    # 2. Probar con STORAGE_FORMAT = "text" (Fallback)
    settings.STORAGE_FORMAT = "text"
    res_text = client.get("/api/v1/pwned/range/21BD1")
    assert res_text.status_code == 200
    assert res_text.json()["prefix"] == "21BD1"






