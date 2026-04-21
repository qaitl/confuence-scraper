"""Quick endpoint tests for Phase 2."""

import pytest
from fastapi.testclient import TestClient

from src.main import app


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


def test_health_endpoint(client):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_index_endpoint(client):
    """Test main page."""
    response = client.get("/")
    assert response.status_code == 200
    assert "Confluence POC" in response.text


def test_tree_endpoint_empty(client):
    """Test tree endpoint when empty."""
    response = client.get("/api/pages/tree")
    assert response.status_code == 200
    data = response.json()
    assert "roots" in data
    assert "total_nodes" in data
    assert "checked_count" in data
    assert data["total_nodes"] == 0


def test_discover_invalid_page_id(client):
    """Test discover with invalid page ID (will fail on API call)."""
    # This will fail because we're using a test token
    # But it validates the endpoint structure
    response = client.post("/api/pages/discover", json={"page_ids": ["999999"]})
    # Could be 400 (bad request) or 500 (API error)
    assert response.status_code in [400, 500]


def test_tree_state_structure(client):
    """Test tree state response structure."""
    response = client.get("/api/pages/tree")
    assert response.status_code == 200
    data = response.json()

    # Validate response schema
    assert isinstance(data["roots"], list)
    assert isinstance(data["total_nodes"], int)
    assert isinstance(data["checked_count"], int)


def test_toggle_nonexistent_page(client):
    """Test toggling a page that doesn't exist."""
    response = client.post("/api/pages/fake-id/toggle", json={"checked": True})
    assert response.status_code == 404


def test_load_children_nonexistent_page(client):
    """Test loading children for nonexistent page."""
    response = client.post("/api/pages/fake-id/load-children", json={"load_linked": True})
    assert response.status_code == 404


def test_export_not_implemented(client):
    """Test export endpoints return 501 (not implemented)."""
    response = client.post("/api/export/start", json={})
    assert response.status_code == 501

    response = client.get("/api/export/progress")
    assert response.status_code == 501


def test_swagger_docs_available(client):
    """Test that Swagger docs are available."""
    response = client.get("/docs")
    assert response.status_code == 200
    assert "Swagger UI" in response.text or "swagger" in response.text.lower()
