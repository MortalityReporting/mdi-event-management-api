import pytest


httpx = pytest.importorskip("httpx")
from fastapi.testclient import TestClient

from api.main import app


def test_info_returns_application_metadata():
    client = TestClient(app)

    response = client.get("/info")

    assert response.status_code == 200
    assert response.json() == {
        "Application": "Raven Event Management API",
        "Version": "0.3.0",
    }
