"""Regression tests ensuring prompt and evaluation routers enforce API key authentication."""
from fastapi.testclient import TestClient

from app.core.database import get_db
from app.core.security import get_api_key
from app.main import app


def _dummy_db():
    yield None


def test_prompt_and_evaluation_routes_reject_unauthenticated_requests():
    app.dependency_overrides[get_db] = _dummy_db
    try:
        client = TestClient(app)
        protected_calls = [
            ("GET", "/api/v1/prompts"),
            ("POST", "/api/v1/prompts"),
            ("POST", "/api/v1/prompts/p1/versions"),
            ("GET", "/api/v1/prompts/p1/versions"),
            ("POST", "/api/v1/prompts/p1/versions/v1/activate"),
            ("GET", "/api/v1/prompts/diff?prompt_id=p1&from_version_id=v1&to_version_id=v2"),
            ("POST", "/api/v1/prompts/p1/golden-examples"),
            ("GET", "/api/v1/prompts/p1/golden-examples"),
            ("POST", "/api/v1/prompts/p1/versions/v1/evaluate"),
        ]
        for method, path in protected_calls:
            resp = client.request(method, path)
            assert resp.status_code == 401, f"{method} {path} expected 401, got {resp.status_code}: {resp.text}"
            assert resp.json().get("detail") == "Missing API key"
    finally:
        app.dependency_overrides.clear()


def test_prompt_and_evaluation_routes_depend_on_get_api_key():
    from app.api.routes.evaluation_routes import router as eval_router
    from app.api.routes.prompt_routes import router as prompt_router

    prompt_deps = [d.dependency for d in prompt_router.dependencies]
    eval_deps = [d.dependency for d in eval_router.dependencies]
    assert get_api_key in prompt_deps
    assert get_api_key in eval_deps
