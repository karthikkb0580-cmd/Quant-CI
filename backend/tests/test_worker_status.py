from fastapi.testclient import TestClient

from backend.app.main import create_app


def test_worker_status_idle():
    app = create_app()

    with TestClient(app) as client:
        response = client.get("/api/v1/worker-status")

        assert response.status_code == 200
        assert response.json() == {
            "status": "idle",
            "upload_worker_busy": False,
            "review_worker_busy": False,
        }


def test_worker_status_upload_busy():
    app = create_app()

    with TestClient(app) as client:
        client.portal.call(app.state.upload_lock.acquire)

        try:
            response = client.get("/api/v1/worker-status")

            assert response.status_code == 200
            assert response.json() == {
                "status": "busy",
                "upload_worker_busy": True,
                "review_worker_busy": False,
            }
        finally:
            client.portal.call(app.state.upload_lock.release)


def test_worker_status_review_busy():
    app = create_app()

    with TestClient(app) as client:
        client.portal.call(app.state.review_lock.acquire)

        try:
            response = client.get("/api/v1/worker-status")

            assert response.status_code == 200
            assert response.json()["status"] == "busy"
            assert response.json()["review_worker_busy"] is True
        finally:
            client.portal.call(app.state.review_lock.release)


def test_worker_status_recovers():
    app = create_app()

    with TestClient(app) as client:
        client.portal.call(app.state.upload_lock.acquire)

        try:
            response = client.get("/api/v1/worker-status")

            assert response.json()["status"] == "busy"
            assert response.json()["upload_worker_busy"] is True
        finally:
            client.portal.call(app.state.upload_lock.release)

        response = client.get("/api/v1/worker-status")

        assert response.json()["status"] == "idle"
