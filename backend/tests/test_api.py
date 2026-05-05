from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_read_main():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_get_projects():
    response = client.get("/api/projects")
    assert response.status_code == 200
    assert "projects" in response.json()
