from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root():
    assert client.get("/").json() == {"message": "hello"}


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["database"] == "connected"
