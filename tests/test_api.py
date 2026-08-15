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

