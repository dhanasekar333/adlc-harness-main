# E2E Tests Reference

End-to-end tests verify complete user flows against a real running environment —
either a local Docker Compose stack or a deployed staging environment.

No mocks. No SQLite substitutes. Real database, real external services (or their
staging equivalents), real Lambda cold-start behaviour.

**Directory:** `backend/tests/e2e/`
**Naming:** `tests/e2e/api/test_<flow_name>.py`

---

## When to write e2e tests

- Critical user-facing flows (login → fetch data → update → delete)
- Flows that cross multiple Lambda services (e.g., `backend_orchestrator` triggers
  `db_management`)
- Regression coverage for production bugs
- Pre-release smoke tests

> **Note:** E2E tests require a running environment. They are not run in the standard
> `pytest tests/unit tests/integration` CI pass. Run them separately:
> `pytest tests/e2e -v -m e2e`

---

## Environment setup

E2E tests read the target base URL from an environment variable:

```python
# tests/e2e/conftest.py
import os
import pytest
import httpx

BASE_URL = os.getenv("E2E_BASE_URL", "http://localhost:8000")
```

Set `E2E_BASE_URL` to point at the environment under test:
- Local docker-compose: `http://localhost:8000`
- Staging: `https://<api-id>.execute-api.<region>.amazonaws.com/staging`

---

## File template

```python
"""E2E tests for <flow_name> flow."""

import os
import pytest
import httpx

BASE_URL = os.getenv("E2E_BASE_URL", "http://localhost:8000")


@pytest.fixture(scope="module")
def api():
    """Synchronous httpx client pointed at the live environment."""
    with httpx.Client(base_url=BASE_URL, timeout=30.0) as client:
        yield client


@pytest.mark.e2e
class Test<FlowName>Flow:

    def test_health_endpoint_is_reachable(self, api):
        # Arrange (nothing — environment must be running)

        # Act
        response = api.get("/health")

        # Assert
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

    def test_create_then_fetch_resource(self, api):
        # Arrange
        payload = {"field": "e2e_test_value", ...}

        # Act — create
        create_response = api.post("/api/<url_prefix>/", json=payload)
        assert create_response.status_code == 201
        resource_id = create_response.json()["id"]

        # Act — fetch
        fetch_response = api.get(f"/api/<url_prefix>/{resource_id}")

        # Assert
        assert fetch_response.status_code == 200
        assert fetch_response.json()["field"] == payload["field"]

    def test_update_resource(self, api):
        # Arrange — create a resource first
        created = api.post("/api/<url_prefix>/", json={...}).json()
        resource_id = created["id"]

        # Act
        response = api.patch(
            f"/api/<url_prefix>/{resource_id}",
            json={"field": "updated_value"},
        )

        # Assert
        assert response.status_code == 200
        assert response.json()["field"] == "updated_value"

    def test_delete_resource(self, api):
        # Arrange — create a resource first
        created = api.post("/api/<url_prefix>/", json={...}).json()
        resource_id = created["id"]

        # Act
        delete_response = api.delete(f"/api/<url_prefix>/{resource_id}")

        # Assert
        assert delete_response.status_code == 204

        # Verify — confirm it is gone
        fetch_response = api.get(f"/api/<url_prefix>/{resource_id}")
        assert fetch_response.status_code == 404
```

---

## Async E2E tests (for async endpoints)

```python
import pytest
import httpx

@pytest.mark.e2e
async def test_async_flow(api):
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30.0) as client:
        # Arrange + Act
        response = await client.get("/api/<endpoint>/")

        # Assert
        assert response.status_code == 200
```

---

## Data cleanup

E2E tests write real data to the database. Always clean up after each test to avoid
polluting the environment:

```python
@pytest.fixture(autouse=True)
def created_ids(api):
    ids = []
    yield ids
    for resource_id in ids:
        api.delete(f"/api/<url_prefix>/{resource_id}")
```

Declare `created_ids` in your test function signature — pytest injects the fixture by that name. Append IDs as resources are created.

---

## Running E2E tests

```bash
# Against local docker-compose
E2E_BASE_URL=http://localhost:8000 pytest tests/e2e -v -m e2e

# Against staging
E2E_BASE_URL=https://<api-id>.execute-api.us-east-1.amazonaws.com/staging \
  pytest tests/e2e -v -m e2e

# Stop on first failure (useful for CI smoke tests)
pytest tests/e2e -v -m e2e -x
```

---

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| Hardcoded localhost URL | Use `E2E_BASE_URL` env var |
| No cleanup after test | Add `autouse` cleanup fixture |
| Running e2e in the same CI stage as unit tests | Run e2e in a separate CI job with a live environment |
| Asserting exact IDs (e.g., `assert id == 1`) | IDs change between runs — assert shape and type only |
| Using `mock_db` or TestClient | E2E uses real `httpx.Client` against a live service |
