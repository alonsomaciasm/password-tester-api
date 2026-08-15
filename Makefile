.PHONY: help dev test benchmark docker-build docker-up docker-down clean

help:
	@echo "======================================================================"
	@echo "                PASSWORD TESTER API - DEVELOPER CLI                   "
	@echo "======================================================================"
	@echo "make dev           - Inicia el servidor Uvicorn local con hot-reload"
	@echo "make test          - Ejecuta la suite completa de tests automatizados (Pytest)"
	@echo "make benchmark     - Ejecuta las pruebas de rendimiento e indización masiva"
	@echo "make docker-build  - Reconstruye la imagen Docker Hardened"
	@echo "make docker-up     - Levanta el clúster Docker Compose en segundo plano"
	@echo "make docker-down   - Detiene los contenedores Docker"
	@echo "make clean         - Limpia archivos temporales y cachés de Python"
	@echo "======================================================================"

dev:
	PYTHONPATH=. uvicorn app.main:app --reload --port 8000

test:
	PYTHONPATH=. pytest tests/

benchmark:
	PYTHONPATH=. python3 scripts/benchmark.py
	PYTHONPATH=. python3 scripts/advanced_benchmark.py
	PYTHONPATH=. python3 scripts/extended_benchmarks.py

docker-build:
	docker compose -f docker/docker-compose.yml build

docker-up:
	docker compose -f docker/docker-compose.yml up -d

docker-down:
	docker compose -f docker/docker-compose.yml down

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
