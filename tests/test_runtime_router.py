from app.main import create_application


def test_runtime_routes_are_registered() -> None:
    paths = {route.path for route in create_application().routes}
    assert "/api/v1/admin/runtime/engines" in paths
    assert "/api/v1/admin/runtime/cache" in paths
    assert "/api/v1/admin/runtime/cache/prune" in paths
