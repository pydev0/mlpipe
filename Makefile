.PHONY: install infra migrate dev test lint worker clean

VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

install:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"

infra:
	docker compose up -d postgres redis minio createbucket

infra-down:
	docker compose down

migrate:
	$(VENV)/bin/alembic upgrade head

migration:
	$(VENV)/bin/alembic revision --autogenerate -m "$(msg)"

dev:
	$(PYTHON) -m uvicorn mlpipe.api.app:create_app --factory --reload --host 0.0.0.0 --port 8000

worker:
	$(VENV)/bin/celery -A mlpipe.worker.app worker --loglevel=info --concurrency=4

test:
	$(PYTHON) -m pytest tests/ -v --tb=short

test-unit:
	$(PYTHON) -m pytest tests/unit/ -v --tb=short

test-cov:
	$(PYTHON) -m pytest tests/ --cov=mlpipe --cov-report=term-missing

lint:
	$(VENV)/bin/ruff check src/ tests/
	$(VENV)/bin/ruff format --check src/ tests/

format:
	$(VENV)/bin/ruff check --fix src/ tests/
	$(VENV)/bin/ruff format src/ tests/

clean:
	rm -rf $(VENV) .pytest_cache .mypy_cache .ruff_cache *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
