"""Tests for FastAPI endpoints."""

from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from ant_tester.api import create_app

ROOT_DIR = Path(__file__).parent.parent.parent
SAMPLE_PROJECT = str(ROOT_DIR / "examples" / "sample_project")
SAMPLE_TESTS = str(ROOT_DIR / "examples" / "sample_tests.json")


@pytest.fixture
def client():
    app = create_app(default_project=SAMPLE_PROJECT, default_tests=SAMPLE_TESTS)
    return TestClient(app)


def test_api_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


def test_api_project_load(client):
    response = client.post("/api/project/load", json={"root_path": SAMPLE_PROJECT})
    assert response.status_code == 200
    data = response.json()
    assert "files" in data
    assert "calculator.py" in data["files"]


def test_api_tests_load(client):
    response = client.post("/api/tests/load", json={"tests_path": SAMPLE_TESTS})
    assert response.status_code == 200
    data = response.json()
    assert "files" in data
    assert "calculator.py" in data["files"]


def test_api_run(client):
    response = client.post(
        "/api/run",
        json={
            "project_path": SAMPLE_PROJECT,
            "tests_path": SAMPLE_TESTS,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "summary" in data
    assert data["summary"]["total_tests"] > 0
    assert data["summary"]["passed"] > 0


def test_api_function_source(client):
    response = client.get(
        "/api/function/source",
        params={
            "file": "calculator.py",
            "function": "add",
            "project_root": SAMPLE_PROJECT,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["file"] == "calculator.py"
    assert data["function"] == "add"
    assert "def add(" in (data["source_code"] or "")
