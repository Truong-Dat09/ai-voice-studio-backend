from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.middleware import HttpObservabilityMiddleware


def create_test_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(HttpObservabilityMiddleware)

    @app.get("/probe")
    async def probe() -> dict[str, bool]:
        return {"ok": True}

    return app


def test_middleware_generates_request_id_and_security_headers() -> None:
    with TestClient(create_test_app()) as client:
        response = client.get("/probe")

    assert response.status_code == 200
    assert response.headers["X-Request-ID"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["Server-Timing"].startswith("app;dur=")


def test_middleware_preserves_valid_client_request_id() -> None:
    request_id = "desktop-client-123"
    with TestClient(create_test_app()) as client:
        response = client.get("/probe", headers={"X-Request-ID": request_id})

    assert response.headers["X-Request-ID"] == request_id


def test_middleware_replaces_oversized_request_id() -> None:
    with TestClient(create_test_app()) as client:
        response = client.get("/probe", headers={"X-Request-ID": "x" * 129})

    generated = response.headers["X-Request-ID"]
    assert generated != "x" * 129
    assert len(generated) == 36
