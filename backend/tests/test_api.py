from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app


def test_health():
    app = create_app(Settings(environment="test"))

    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["version"] == "2.0.0"


def test_readiness():
    app = create_app(Settings(environment="test"))

    with TestClient(app) as client:
        response = client.get("/api/v1/readiness")

    assert response.status_code == 200
    assert response.json()["upload_limit_bytes"] == 500_000_000
    assert response.json()["max_concurrent_jobs"] == 1


def test_request_security_headers():
    app = create_app(Settings(environment="test"))

    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["Cache-Control"] == "no-store"
    assert len(response.headers["X-Request-ID"]) == 32


def test_unknown_endpoint():
    app = create_app(Settings(environment="test"))

    with TestClient(app) as client:
        response = client.get("/api/v1/unknown")

    assert response.status_code == 404


def test_production_disables_documentation():
    app = create_app(Settings(environment="production"))

    with TestClient(app) as client:
        response = client.get("/docs")

    assert response.status_code == 404


def test_configuration_isolation():
    app = create_app(
        Settings(
            environment="test",
            max_upload_bytes=100_000_000,
        )
    )

    with TestClient(app) as client:
        response = client.get("/api/v1/readiness")

    assert response.json()["upload_limit_bytes"] == 100_000_000
