import re

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def preflight(origin: str):
    return client.options(
        "/me",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )


def test_allowed_origin_passes_preflight():
    response = preflight("http://localhost:3000")
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "authorization" in response.headers["access-control-allow-headers"].lower()


def test_unknown_origin_is_not_allowed():
    response = preflight("https://evil.example")
    assert "access-control-allow-origin" not in response.headers


def test_simple_request_from_allowed_origin_gets_cors_header():
    response = client.get(
        "/pets/not-a-uuid", headers={"Origin": "http://localhost:3000"}
    )
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def api_operations() -> list[tuple[str, str]]:
    return sorted(
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        for method in operations
    )


@pytest.mark.parametrize(("method", "path"), api_operations())
def test_every_api_operation_passes_preflight(method: str, path: str):
    concrete = re.sub(r"\{[^}]+\}", "00000000-0000-0000-0000-000000000000", path)
    response = client.options(
        concrete,
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": method,
            "Access-Control-Request-Headers": "authorization, content-type",
        },
    )
    assert response.status_code == 200, response.text
    allowed = response.headers["access-control-allow-methods"].split(", ")
    assert method in allowed


def test_preflight_allows_only_the_methods_the_api_uses():
    response = preflight("http://localhost:3000")
    allowed = set(response.headers["access-control-allow-methods"].split(", "))
    used = {method for method, _ in api_operations()}
    assert allowed - {"OPTIONS"} == used
