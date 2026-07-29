from app.main import create_application


def test_projects_api_keys_and_batch_routes_are_registered() -> None:
    application = create_application()
    routes = {
        (route.path, method)
        for route in application.routes
        for method in getattr(route, "methods", set())
    }

    assert ("/api/v1/api-keys", "GET") in routes
    assert ("/api/v1/api-keys", "POST") in routes
    assert ("/api/v1/api-keys/{key_id}", "DELETE") in routes
    assert ("/api/v1/projects", "GET") in routes
    assert ("/api/v1/projects", "POST") in routes
    assert ("/api/v1/projects/{project_id}/jobs", "GET") in routes
    assert ("/api/v1/jobs/batch", "POST") in routes
