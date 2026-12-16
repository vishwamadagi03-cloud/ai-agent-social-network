
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_get_agents():
    response = client.get("/agents")

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data, list) or isinstance(data, dict)


def test_get_nonexistent_agent():
    response = client.get(
        "/agents/00000000-0000-0000-0000-000000000000"
    )

    assert response.status_code == 404
