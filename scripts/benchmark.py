import time
import statistics
import requests
import json

BASE_URL = "http://127.0.0.1:8000"
ADMIN_TOKEN = "secret-admin-token-67890"

def run_benchmarks():
    print("==========================================================================")
    print("                EVALUACIÓN DE RENDIMIENTO: PASSWORD TESTER API            ")
    print("==========================================================================")

    # 1. Obtener Métricas del Sistema y Consumo de Recursos
    res_stats = requests.get(f"{BASE_URL}/api/v1/stats").json()
    print("\n--- [1] MÉTRICAS DE ARQUITECTURA Y ESTADO DEL SISTEMA ---")
    print(f"Total de Sharded Buckets (Índices): {res_stats.get('total_sharded_buckets')}")
    print(f"Motor de Búsqueda Activo:           {res_stats.get('search_engine')}")
    print(f"URL de Diccionario:                 {res_stats.get('dictionary_url')}")
    
    res_mem = res_stats.get("resource_usage", {})
    print(f"Uso de Memoria RAM:                 {res_mem.get('ram_usage_mb')} MB / {res_mem.get('ram_limit_mb')} MB ({res_mem.get('ram_percent')}%)")

    # 2. Benchmark de Latencia: Consultas k-Anonymity (/pwned/range/{prefix})
    # Prefijos conocidos y no existentes
    prefixes = ["21BD1", "00000", "FFFFF", "ABCDE", "12345", "77777", "99999", "A1B2C", "D4E5F", "55555"]
    latencies_k_anon = []

    print("\n--- [2] EVALUACIÓN DE LATENCIA: CONSULTAS k-ANONYMITY (100 Peticiones) ---")
    for _ in range(10):
        for p in prefixes:
            start = time.perf_counter()
            r = requests.get(f"{BASE_URL}/api/v1/pwned/range/{p}")
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            if r.status_code == 200:
                latencies_k_anon.append(elapsed_ms)

    avg_k = statistics.mean(latencies_k_anon)
    std_k = statistics.stdev(latencies_k_anon)
    min_k = min(latencies_k_anon)
    max_k = max(latencies_k_anon)
    p95_k = statistics.quantiles(latencies_k_anon, n=20)[18]  # 95th percentile
    p99_k = statistics.quantiles(latencies_k_anon, n=100)[98] # 99th percentile

    print(f"Número de Muestras:  {len(latencies_k_anon)}")
    print(f"Latencia Promedio:   {avg_k:.2f} ms ± {std_k:.2f} ms")
    print(f"Mínimo / Máximo:     {min_k:.2f} ms / {max_k:.2f} ms")
    print(f"Percentil 95 (P95):  {p95_k:.2f} ms")
    print(f"Percentil 99 (P99):  {p99_k:.2f} ms")

    # 3. Benchmark de Generación de Passphrases NIST SP 800-63B (/generate/passphrase)
    latencies_passphrase = []
    languages = ["es", "en", "fr", "de", "pt"]

    print("\n--- [3] EVALUACIÓN DE LATENCIA: GENERADOR DE PASSPHRASES MULTI-IDIOMA ---")
    for lang in languages:
        for _ in range(10):
            start = time.perf_counter()
            r = requests.post(f"{BASE_URL}/api/v1/generate/passphrase", json={
                "word_count": 4,
                "language": lang,
                "include_number": True,
                "separator": "-"
            })
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            if r.status_code == 200:
                latencies_passphrase.append(elapsed_ms)

    avg_p = statistics.mean(latencies_passphrase)
    std_p = statistics.stdev(latencies_passphrase)
    p95_p = statistics.quantiles(latencies_passphrase, n=20)[18]

    print(f"Número de Muestras:  {len(latencies_passphrase)}")
    print(f"Latencia Promedio:   {avg_p:.2f} ms ± {std_p:.2f} ms")
    print(f"Percentil 95 (P95):  {p95_p:.2f} ms")

    # 4. Benchmark de Evaluación de Fortaleza y Entropía (/strength/assess)
    latencies_strength = []
    print("\n--- [4] EVALUACIÓN DE LATENCIA: CÁLCULO DE ENTROPÍA DE SHANNON ---")
    for _ in range(50):
        start = time.perf_counter()
        r = requests.post(f"{BASE_URL}/api/v1/strength/assess", json={
            "length": 16,
            "has_lowercase": True,
            "has_uppercase": True,
            "has_digits": True,
            "has_symbols": True,
            "has_unicode": False
        })
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        if r.status_code == 200:
            latencies_strength.append(elapsed_ms)

    avg_s = statistics.mean(latencies_strength)
    std_s = statistics.stdev(latencies_strength)

    print(f"Número de Muestras:  {len(latencies_strength)}")
    print(f"Latencia Promedio:   {avg_s:.2f} ms ± {std_s:.2f} ms")

    # Resumen en Formato de Markdown para Artículo Científico
    print("\n==========================================================================")
    print("           TABLA CONSOLIDADA DE RESULTADOS (FORMATO ARTÍCULO)             ")
    print("==========================================================================")
    print("| Métrica de Rendimiento | Muestras | Promedio (ms) | P95 (ms) | P99 (ms) |")
    print("| :--- | :---: | :---: | :---: | :---: |")
    print(f"| k-Anonymity Range Search (1M Records) | {len(latencies_k_anon)} | {avg_k:.2f} ms | {p95_k:.2f} ms | {p99_k:.2f} ms |")
    print(f"| Generación Passphrase (NIST 800-63B) | {len(latencies_passphrase)} | {avg_p:.2f} ms | {p95_p:.2f} ms | N/A |")
    print(f"| Análisis Entropía de Shannon | {len(latencies_strength)} | {avg_s:.2f} ms | {statistics.quantiles(latencies_strength, n=20)[18]:.2f} ms | N/A |")
    print("==========================================================================")

if __name__ == "__main__":
    run_benchmarks()
