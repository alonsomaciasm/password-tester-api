"""
Script de prueba de estrés LOCAL para password-tester-api.
Uso:
  TARGET_URL=http://localhost:8000 .venv/bin/python tests/03_stress_local.py
"""

import asyncio
import json
import os
import statistics
import time
import httpx

TARGET_URL = os.getenv("TARGET_URL", "http://localhost:8000")
CONCURRENCY = int(os.getenv("CONCURRENCY", "20"))
TOTAL_REQUESTS = int(os.getenv("TOTAL_REQUESTS", "200"))


async def worker(client: httpx.AsyncClient, queue: asyncio.Queue, latencies: list, errors: list):
    while not queue.empty():
        _ = await queue.get()
        t0 = time.perf_counter()
        try:
            resp = await client.get(f"{TARGET_URL}/health")
            if resp.status_code >= 400:
                errors.append(resp.status_code)
            else:
                latencies.append((time.perf_counter() - t0) * 1000)
        except Exception as exc:
            errors.append(str(exc))
        finally:
            queue.task_done()


async def main():
    queue: asyncio.Queue = asyncio.Queue()
    for i in range(TOTAL_REQUESTS):
        queue.put_nowait(i)

    latencies: list[float] = []
    errors: list = []
    t_start = time.perf_counter()

    async with httpx.AsyncClient(timeout=10.0) as client:
        tasks = [asyncio.create_task(worker(client, queue, latencies, errors)) for _ in range(CONCURRENCY)]
        await asyncio.gather(*tasks)

    elapsed = time.perf_counter() - t_start
    latencies.sort()
    summary = {
        "target": TARGET_URL,
        "mode": "local",
        "total_requests": TOTAL_REQUESTS,
        "concurrency": CONCURRENCY,
        "success_count": len(latencies),
        "error_count": len(errors),
        "rps": round(TOTAL_REQUESTS / elapsed, 2) if elapsed > 0 else 0,
        "p50_ms": round(statistics.median(latencies), 2) if latencies else None,
        "p95_ms": round(latencies[int(len(latencies) * 0.95)], 2) if latencies else None,
        "p99_ms": round(latencies[int(len(latencies) * 0.99)], 2) if latencies else None,
    }
    with open("stress_password_local.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
