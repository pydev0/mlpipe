"""Integration tests for the API layer.

These require Postgres, Redis, and MinIO running (via `make infra`).
Run with: pytest tests/integration/ -m integration
"""
import pytest
from httpx import ASGITransport, AsyncClient

from mlpipe.api.app import create_app


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.integration
@pytest.mark.asyncio
class TestHealthEndpoint:
    async def test_health(self, client):
        resp = await client.get("/api/v1/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] in ("healthy", "degraded")


@pytest.mark.integration
@pytest.mark.asyncio
class TestPipelineEndpoints:
    async def test_register_and_list(self, client):
        body = {
            "name": "test_pipeline",
            "version_hash": "abc123def456",
            "step_definitions": {"step1": {"name": "step1", "dependencies": []}},
            "dag_edges": {"step1": []},
        }
        resp = await client.post("/api/v1/pipelines/", json=body)
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "test_pipeline"
        pipeline_id = data["id"]

        # List
        resp = await client.get("/api/v1/pipelines/")
        assert resp.status_code == 200
        names = [p["name"] for p in resp.json()]
        assert "test_pipeline" in names

        # Get by ID
        resp = await client.get(f"/api/v1/pipelines/{pipeline_id}")
        assert resp.status_code == 200

    async def test_register_idempotent(self, client):
        body = {
            "name": "idempotent",
            "version_hash": "same_hash_123",
            "step_definitions": {},
            "dag_edges": {},
        }
        r1 = await client.post("/api/v1/pipelines/", json=body)
        r2 = await client.post("/api/v1/pipelines/", json=body)
        assert r1.json()["id"] == r2.json()["id"]
