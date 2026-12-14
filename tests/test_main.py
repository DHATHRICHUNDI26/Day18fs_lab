
from fastapi.testclient import TestClient

from day18lab.main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "Day18Lab API is running"


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_items():
    response = client.get("/api/items")
    assert response.status_code == 200
    assert len(response.json()["items"]) == 3
