import time
import statistics
import concurrent.futures
import requests
import json
from app.core.config import settings
from app.services.pwned_service import pwned_service

BASE_URL = "http://127.0.0.1:8000"

def run_advanced_benchmarks():
    print("==========================================================================")
    print("      ESTUDIO EXPERIMENTAL Y BENCHMARK DE RENDIMIENTO AVANZADO            ")
    print("==========================================================================")

    prefixes_test = ["21BD1", "00000", "12345", "A1B2C", "D4E5F", "55555", "77777", "99999", "ABCDE", "11111"]

    # --------------------------------------------------------------------------
    # EXPERIMENTO 1: COMPARATIVA DE ALGORITMOS IN-PROCESS (binary_mmap vs linear_text)
    # --------------------------------------------------------------------------
    print("\n--- EXPERIMENTO 1: COMPARATIVA DE ALGORITMOS (binary_mmap vs linear_text) ---")
    
    # 1.1 Medir binary_mmap in-process
    latencies_mmap = []
    for _ in range(20):
        for p in prefixes_test:
            start = time.perf_counter()
            pwned_service._search_binary_mmap(p)
            latencies_mmap.append((time.perf_counter() - start) * 1000.0)
            
    avg_mmap = statistics.mean(latencies_mmap)
    p95_mmap = statistics.quantiles(latencies_mmap, n=20)[18]

    # 1.2 Medir linear_text in-process
    latencies_linear = []
    for _ in range(20):
        for p in prefixes_test:
            start = time.perf_counter()
            pwned_service._search_linear_text(p)
            latencies_linear.append((time.perf_counter() - start) * 1000.0)

    avg_linear = statistics.mean(latencies_linear)
    p95_linear = statistics.quantiles(latencies_linear, n=20)[18]
    speedup = avg_linear / max(avg_mmap, 0.0001)

    print(f"Motor binary_mmap:  Promedio = {avg_mmap:.4f} ms | P95 = {p95_mmap:.4f} ms")
    print(f"Motor linear_text:  Promedio = {avg_linear:.4f} ms | P95 = {p95_linear:.4f} ms")
    print(f"Factor de Aceleración (Speedup): {speedup:.2f}x más rápido")

    # --------------------------------------------------------------------------
    # EXPERIMENTO 2: EFICIENCIA DEL FILTRO DE BLOOM (HIT vs MISS 0 I/O)
    # --------------------------------------------------------------------------
    print("\n--- EXPERIMENTO 2: EVALUACIÓN DE FILTRO DE BLOOM (0 I/O DISCO) ---")
    # Usar prefijos HEX válidos
    hit_prefixes = ["21BD1", "00000", "12345", "ABCDE"] 
    miss_prefixes = ["FFFFF", "EEEE1", "DDDD2", "CCCC3"]

    latencies_hit = []
    latencies_miss = []

    for _ in range(50):
        for p in hit_prefixes:
            start = time.perf_counter()
            pwned_service.search_prefix(p)
            latencies_hit.append((time.perf_counter() - start) * 1000.0)

        for p in miss_prefixes:
            start = time.perf_counter()
            pwned_service.search_prefix(p)
            latencies_miss.append((time.perf_counter() - start) * 1000.0)

    avg_hit = statistics.mean(latencies_hit)
    avg_miss = statistics.mean(latencies_miss)
    io_reduction = ((avg_hit - avg_miss) / max(avg_hit, 0.0001)) * 100.0

    print(f"Prefijos Existentes (Bloom HIT + mmap):     Promedio = {avg_hit:.4f} ms")
    print(f"Prefijos Inexistentes (Bloom MISS - 0 I/O):    Promedio = {avg_miss:.4f} ms")
    print(f"Ahorro de Tiempo de Respuesta por Bloom:       {io_reduction:.2f}% de reducción de latencia")

    # --------------------------------------------------------------------------
    # EXPERIMENTO 3: PRUEBA DE CARGA Y CONCURRENCIA MÁXIMA (RPS - Throughput HTTP)
    # --------------------------------------------------------------------------
    print("\n--- EXPERIMENTO 3: PRUEBA DE CARGA Y CONCURRENCIA MÁXIMA (RPS HTTP) ---")
    
    def send_request(url):
        try:
            r = requests.get(url, timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    concurrency_levels = [10, 50, 100, 200]
    rps_results = {}

    for workers in concurrency_levels:
        total_requests = workers * 10
        urls = [f"{BASE_URL}/api/v1/pwned/range/21BD1" for _ in range(total_requests)]
        
        start_time = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(send_request, urls))
        
        total_time = time.perf_counter() - start_time
        success_rate = (results.count(True) / total_requests) * 100.0
        rps = total_requests / total_time
        rps_results[workers] = {"rps": rps, "total_time": total_time, "success": success_rate}
        
        print(f"Concurrencia: {workers:3d} usuarios | RPS: {rps:6.2f} req/s | Éxito: {success_rate:.1f}% | Tiempo Total: {total_time:.2f} s")

    # --------------------------------------------------------------------------
    # GENERAR RESUMEN CIENTÍFICO FINAL
    # --------------------------------------------------------------------------
    max_rps = max(r["rps"] for r in rps_results.values())
    print("\n==========================================================================")
    print("             RESUMEN CONSOLIDADO DE RESULTADOS AVANZADOS                  ")
    print("==========================================================================")
    print(f"1. Speedup Algorítmico (binary_mmap vs linear_text): {speedup:.2f}x")
    print(f"2. Latencia de Filtro de Bloom (0 I/O):              {avg_miss:.4f} ms")
    print(f"3. Ahorro de Latencia por Filtro de Bloom:           {io_reduction:.2f}%")
    print(f"4. Rendimiento Máximo Soportado (Throughput RPS):    {max_rps:.2f} req/seg")
    print("==========================================================================")

    return {
        "avg_mmap": avg_mmap,
        "p95_mmap": p95_mmap,
        "avg_linear": avg_linear,
        "p95_linear": p95_linear,
        "speedup": speedup,
        "avg_hit": avg_hit,
        "avg_miss": avg_miss,
        "io_reduction": io_reduction,
        "rps_results": rps_results
    }

if __name__ == "__main__":
    run_advanced_benchmarks()
