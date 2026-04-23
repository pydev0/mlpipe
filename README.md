# MLPipe

Production-grade ML Pipeline Engine with DAG execution, artifact tracking, caching, and distributed processing.

## Features

- **SDK** — `@step` and `@pipeline` decorators for defining ML pipelines in pure Python
- **DAG Engine** — Topological sort with concurrent execution of independent steps
- **Caching** — SHA-256 input hashing with Redis-backed skip of unchanged steps
- **Retry** — Exponential backoff with configurable policies and jitter
- **Artifact Tracking** — S3/MinIO storage with lineage tracking per step
- **Pipeline Versioning** — Auto-version via content hashing (like Terraform)
- **REST API** — Register pipelines, submit runs, check status, cancel, query lineage
- **Observability** — structlog JSON logging with execution metrics

## Tech Stack

Python 3.11+ · FastAPI · SQLAlchemy (async) · PostgreSQL · Redis · Celery · MinIO (S3) · structlog

## Quick Start

```bash
# Install
make install

# Start infrastructure (Postgres, Redis, MinIO)
make infra

# Run database migrations
make migrate

# Start API server
make dev

# Start Celery worker (separate terminal)
make worker
```

## Usage

### Define a Pipeline

```python
from mlpipe.sdk import step, pipeline, RetryPolicy

@step(name="load_data")
def load_data(ctx):
    data = fetch_from_source()
    ctx.log_metric("rows", len(data))
    return data

@step(name="train", dependencies=["load_data"], cacheable=False)
def train(ctx, load_data=None):
    model = train_model(load_data)
    ctx.log_artifact("model.pkl", serialize(model))
    ctx.log_metric("accuracy", 0.95)
    return model

@step(name="evaluate", dependencies=["train"],
      retry=RetryPolicy(max_attempts=3, base_delay=1.0))
def evaluate(ctx, train=None):
    return run_evaluation(train)

@pipeline(name="training_pipeline")
def my_pipeline():
    return [load_data, train, evaluate]
```

### Run Locally

```python
import asyncio
from mlpipe.engine.executor import execute_pipeline

report = asyncio.run(execute_pipeline(my_pipeline, parameters={"lr": 0.01}))
for name, result in report.step_results.items():
    print(f"{name}: {result.duration:.3f}s, cache_hit={result.cache_hit}")
```

### Run via API

```bash
# Register pipeline
curl -X POST http://localhost:8000/api/v1/pipelines/ \
  -H "Content-Type: application/json" \
  -d '{"name": "my_pipe", "version_hash": "abc123", "step_definitions": {...}, "dag_edges": {...}}'

# Submit run
curl -X POST http://localhost:8000/api/v1/runs/ \
  -H "Content-Type: application/json" \
  -d '{"pipeline_version_id": "<uuid>", "parameters": {"lr": 0.01}}'

# Check status
curl http://localhost:8000/api/v1/runs/<run_id>

# Get artifact lineage
curl http://localhost:8000/api/v1/runs/<run_id>/lineage

# Cancel run
curl -X POST http://localhost:8000/api/v1/runs/<run_id>/cancel
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/pipelines/` | Register pipeline |
| `GET` | `/api/v1/pipelines/` | List pipelines |
| `GET` | `/api/v1/pipelines/{id}` | Get pipeline |
| `POST` | `/api/v1/runs/` | Submit run (202) |
| `GET` | `/api/v1/runs/` | List runs |
| `GET` | `/api/v1/runs/{id}` | Run status + steps |
| `POST` | `/api/v1/runs/{id}/cancel` | Cancel run |
| `GET` | `/api/v1/runs/{id}/lineage` | Artifact lineage |
| `GET` | `/api/v1/health` | Health check |

## Project Structure

```
src/mlpipe/
├── sdk/          # @step, @pipeline decorators, StepContext, types
├── engine/       # DAG sort, executor, cache, retry, step runner
├── api/          # FastAPI app, endpoints, middleware
├── schemas/      # Pydantic request/response models
├── models/       # SQLAlchemy ORM models
├── services/     # Business logic layer
├── store/        # Artifact storage (abstract + S3 + local)
└── worker/       # Celery tasks
```

## Testing

```bash
make test          # All tests
make test-unit     # Unit tests only (no infra needed)
make test-cov      # With coverage report
```

## Examples

```bash
# Simple ETL pipeline
python examples/simple_pipeline.py

# ML training pipeline (ingest → preprocess → train → evaluate → register)
python examples/ml_training.py
```

## License

MIT
