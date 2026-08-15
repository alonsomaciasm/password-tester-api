import requests
import json

BASE_URL = "http://127.0.0.1:8000"
ADMIN_TOKEN = "secret-admin-token-67890"
CLIENT_API_KEY = "secret-client-api-key-12345"

endpoints_to_test = [
    ("1. Dashboard Raíz", "GET", "/", None, None, 200),
    ("2. Dashboard Alias", "GET", "/dashboard", None, None, 200),
    ("3. Swagger UI Docs", "GET", "/docs", None, None, 200),
    ("4. ReDoc UI Docs", "GET", "/redoc", None, None, 200),
    ("5. Métricas Prometheus", "GET", "/metrics", None, None, 200),
    ("6. Healthcheck", "GET", "/health", None, None, 200),
    ("7. k-Anonymity Range", "GET", "/api/v1/pwned/range/21BD1", None, None, 200),
    ("8. Evaluación Entropía", "POST", "/api/v1/strength/assess", {"length": 16, "has_lowercase": True, "has_uppercase": True, "has_digits": True, "has_symbols": True}, None, 200),
    ("9. Generador Passphrase", "POST", "/api/v1/generate/passphrase", {"word_count": 4, "language": "es", "include_number": True, "separator": "-"}, None, 200),
    ("10. Estadísticas Servidor", "GET", "/api/v1/stats", None, None, 200),
    ("11. Admin Status Descarga", "GET", "/api/v1/admin/download-status", None, {"X-Admin-Token": ADMIN_TOKEN}, 200),
]

def verify_all_endpoints():
    print("==========================================================================")
    print("    VERIFICACIÓN Y PRUEBA EN VIVO DE LOS 11 ENDPOINTS DE LA API          ")
    print("==========================================================================")
    
    passed_count = 0

    for name, method, path, json_body, headers, expected_status in endpoints_to_test:
        url = f"{BASE_URL}{path}"
        try:
            if method == "GET":
                r = requests.get(url, headers=headers, timeout=5)
            else:
                r = requests.post(url, json=json_body, headers=headers, timeout=5)
            
            is_ok = r.status_code == expected_status
            if is_ok:
                passed_count += 1
                status_str = f"✅ ÉXITO ({r.status_code} OK)"
            else:
                status_str = f"❌ FALLÓ ({r.status_code} != {expected_status})"

            print(f"{name:<28} | Método: {method:4} | Ruta: {path:<32} | {status_str}")
        except Exception as e:
            print(f"{name:<28} | Método: {method:4} | Ruta: {path:<32} | ❌ ERROR: {e}")

    print("==========================================================================")
    print(f"RESULTADO FINAL: {passed_count}/{len(endpoints_to_test)} Endpoints Probados y Funcionando Correctamente.")
    print("==========================================================================")

if __name__ == "__main__":
    verify_all_endpoints()
