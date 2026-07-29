from __future__ import annotations

from fastapi.testclient import TestClient

from app.api import API_PREFIX
from app.main import create_application


def test_phase7_api_prefix_is_versioned() -> None:
    assert API_PREFIX == "/api/v1"


def test_system_info_is_in_openapi() -> None:
    application = create_application()
    schema = application.openapi()
    assert "/api/v1/system/info" in schema["paths"]


def test_openapi_has_production_tags() -> None:
    application = create_application()
    schema = application.openapi()
    tag_names = {item["name"] for item in schema["tags"]}
    assert {"System", "Jobs", "Runtime", "Models"}.issubset(tag_names)


def test_validation_errors_use_standard_envelope() -> None:
    application = create_application()
    with TestClient(application, raise_server_exceptions=False) as client:
        response = client.get("/api/v1/jobs", params={"page": 0})
    assert response.status_code in {401, 422}
    body = response.json()
    assert body["success"] is False
    assert "error" in body
    assert "meta" in body


def test_unknown_route_uses_standard_envelope() -> None:
    application = create_application()
    with TestClient(application, raise_server_exceptions=False) as client:
        response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "http_404"
