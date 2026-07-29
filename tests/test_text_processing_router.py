from app.main import create_application


def test_text_processing_preview_route_is_registered() -> None:
    application = create_application()
    paths = {route.path for route in application.routes}
    assert "/api/v1/text-processing/preview" in paths
