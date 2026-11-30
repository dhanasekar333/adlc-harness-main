# Component Tests Reference

Component tests verify a single Lambda service end-to-end — from HTTP request through
all its internal layers — while mocking anything outside that service boundary
(external HTTP APIs, email providers, S3, etc.).

The database can be real (SQLite in-memory) or mocked depending on what is being tested.

**Directory:** `backend/tests/component/`
**Naming:** `tests/component/services/test_<service_name>.py`

---

## When to write component tests

- Verifying a complete Lambda service (`backend_orchestrator`, `db_management`) behaves
  correctly for a specific scenario end-to-end
- Testing cross-cutting concerns: auth middleware, error response format, logging
- Testing that the service handles upstream failures gracefully (external API down, timeout)
- Smoke-testing service startup (`create_app()` completes without error)

---

## What to mock vs what to keep real

| Dependency | Mock in component test? |
|---|---|
| SQLAlchemy DB session | No — use SQLite in-memory via `db_session` fixture |
| External HTTP API calls (OpenAI, GitHub) | Yes — mock at the import site |
| Email / SMS providers | Yes |
| AWS services (S3, SQS, Secrets Manager) | Yes |
| Internal libs (config, logger, exceptions) | No — let them run normally |

---

## File template

```python
"""Component tests for the <service_name> service."""

import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from fastapi.testclient import TestClient

from services.<service_name>.server import create_app


@pytest.fixture(scope="module")
def app():
    """Create the service app once for all component tests in this module."""
    return create_app()


@pytest.fixture(scope="function")
def service_client(app, db_session):
    """TestClient with real DB and external services mocked."""
    from libs.db_management.session import get_db

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.mark.component
class TestServiceStartup:

    def test_app_creates_without_error(self):
        # Arrange + Act
        app = create_app()

        # Assert
        assert app is not None
        assert app.title  # has a title configured

    def test_health_endpoint_returns_ok(self, service_client):
        # Arrange (nothing)

        # Act
        response = service_client.get("/health")

        # Assert
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


@pytest.mark.component
class TestServiceWithExternalApiMocked:

    def test_handles_external_api_failure_gracefully(self, service_client, mocker):
        # Arrange — simulate external API being down
        mocker.patch(
            "services.<service_name>.routes.<module>.router.<external_client>",
            side_effect=Exception("upstream timeout"),
        )

        # Act
        response = service_client.post("/api/<endpoint>/", json={...})

        # Assert
        assert response.status_code in (500, 503)
        assert "error" in response.json() or "detail" in response.json()

    def test_returns_correct_response_shape_on_success(self, service_client, mocker):
        # Arrange — mock external call to return controlled data
        mock_response = MagicMock()
        mock_response.json.return_value = {"result": "mocked"}
        mocker.patch(
            "services.<service_name>.routes.<module>.router.<external_client>.get",
            return_value=mock_response,
        )

        # Act
        response = service_client.get("/api/<endpoint>/")

        # Assert
        assert response.status_code == 200
        body = response.json()
        assert "result" in body
```

---

## Testing error response format

This project uses FastAPI's default error format. Verify the shape is consistent:

```python
@pytest.mark.component
def test_404_response_has_detail_field(service_client):
    # Arrange (nothing)

    # Act
    response = service_client.get("/api/<resource>/999999")

    # Assert
    assert response.status_code == 404
    assert "detail" in response.json()


@pytest.mark.component
def test_422_response_has_detail_field(service_client):
    # Arrange
    payload = {}   # missing required fields

    # Act
    response = service_client.post("/api/<resource>/", json=payload)

    # Assert
    assert response.status_code == 422
    assert "detail" in response.json()
```

---

## Testing auth middleware (if JWT auth is implemented)

```python
@pytest.mark.component
class TestAuthMiddleware:

    def test_protected_endpoint_returns_401_without_token(self, service_client):
        # Arrange (no Authorization header)

        # Act
        response = service_client.get("/api/<protected_endpoint>/")

        # Assert
        assert response.status_code == 401

    def test_protected_endpoint_returns_403_with_invalid_token(self, service_client):
        # Arrange
        headers = {"Authorization": "Bearer invalid.token.here"}

        # Act
        response = service_client.get("/api/<protected_endpoint>/", headers=headers)

        # Assert
        assert response.status_code in (401, 403)
```

---

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| Mocking internal libs (config, logger) | Let them run — component tests should exercise the full service internals |
| Using `mock_db` instead of `db_session` | Use real SQLite so DB queries are actually validated |
| One giant test that covers multiple scenarios | Split into focused tests, one scenario each |
