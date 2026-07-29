from app.main import create_application


def test_documents_routes_are_registered() -> None:
    paths = {route.path for route in create_application().routes}
    assert "/api/v1/documents" in paths
    assert "/api/v1/documents/formats" in paths
    assert "/api/v1/documents/{document_id}" in paths
    assert "/api/v1/documents/{document_id}/chapters" in paths
