from fastapi.testclient import TestClient

from app.main import app, get_queue


class DummyQueue:
    async def ping(self) -> bool:
        return True


def override_queue() -> DummyQueue:
    return DummyQueue()


def test_health_endpoint() -> None:
    app.dependency_overrides[get_queue] = override_queue
    with TestClient(app) as client:
        response = client.get("/health")
    app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["redis"] is True
