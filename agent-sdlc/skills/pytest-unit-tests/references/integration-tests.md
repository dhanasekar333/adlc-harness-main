# Integration Tests Reference

Integration tests verify that components work together correctly — from HTTP request
through the router, into the repository, and down to the database.

Uses FastAPI `TestClient` with a real SQLite in-memory database (via `get_db` override).
No external services (email, S3, third-party APIs) are called — mock those if present.

**Directory:** `backend/tests/integration/`
**Naming:** `tests/integration/routes/test_<module_name>_routes.py`

---

## When to write integration tests

- FastAPI route handlers (`routes/*/router.py`)
- Multi-step flows that span router → repository → DB
- Verifying HTTP status codes, response schemas, and error responses

---

## File template

```python
"""Integration tests for <module_name> routes."""

import pytest


@pytest.mark.integration
class Test<PascalName>Create:

    def test_returns_201_with_valid_payload(self, client):
        # Arrange
        payload = {"field": "value", ...}  # use real fields from <PascalName>Create

        # Act
        response = client.post("/api/<url_prefix>/", json=payload)

        # Assert
        assert response.status_code == 201
        data = response.json()
        assert data["id"] is not None
        assert data["field"] == payload["field"]

    def test_returns_422_when_required_field_missing(self, client):
        # Arrange
        payload = {}

        # Act
        response = client.post("/api/<url_prefix>/", json=payload)

        # Assert
        assert response.status_code == 422


@pytest.mark.integration
class Test<PascalName>GetOne:

    def test_returns_200_for_existing_resource(self, client):
        # Arrange
        created = client.post("/api/<url_prefix>/", json={...}).json()

        # Act
        response = client.get(f"/api/<url_prefix>/{created['id']}")

        # Assert
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

    def test_returns_404_for_nonexistent_id(self, client):
        # Arrange (nothing — ID that cannot exist)

        # Act
        response = client.get("/api/<url_prefix>/999999")

        # Assert
        assert response.status_code == 404


@pytest.mark.integration
class Test<PascalName>Update:

    def test_partial_update_returns_200_with_updated_field(self, client):
        # Arrange
        created = client.post("/api/<url_prefix>/", json={...}).json()

        # Act
        response = client.patch(
            f"/api/<url_prefix>/{created['id']}",
            json={"field": "new_value"},
        )

        # Assert
        assert response.status_code == 200
        assert response.json()["field"] == "new_value"

    def test_update_nonexistent_returns_404(self, client):
        # Arrange (nothing)

        # Act
        response = client.patch("/api/<url_prefix>/999999", json={"field": "x"})

        # Assert
        assert response.status_code == 404


@pytest.mark.integration
class Test<PascalName>Delete:

    def test_delete_existing_returns_204(self, client):
        # Arrange
        created = client.post("/api/<url_prefix>/", json={...}).json()

        # Act
        response = client.delete(f"/api/<url_prefix>/{created['id']}")

        # Assert
        assert response.status_code == 204

    def test_delete_nonexistent_returns_404(self, client):
        # Arrange (nothing)

        # Act
        response = client.delete("/api/<url_prefix>/999999")

        # Assert
        assert response.status_code == 404
```

---

## Parametrized invalid payload tests

```python
@pytest.mark.integration
@pytest.mark.parametrize("invalid_payload,expected_status", [
    ({},                           422),   # empty body
    ({"field": None},              422),   # null required field
    ({"field": ""},                422),   # empty string
    ({"field": "a" * 1000},        422),   # exceeds max length
])
def test_create_rejects_invalid_payloads(client, invalid_payload, expected_status):
    # Arrange + Act
    response = client.post("/api/<url_prefix>/", json=invalid_payload)

    # Assert
    assert response.status_code == expected_status
```

---

## Health endpoint

Always test the `/health` endpoint — it should return 200. Using the `client` fixture
is acceptable for convenience even though the `/health` handler itself has no DB dependency:

```python
@pytest.mark.integration
def test_health_endpoint_returns_200(client):
    # Arrange (nothing)

    # Act
    response = client.get("/health")

    # Assert
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
```

---

## Fixtures used

- `client` — from `conftest.py`: FastAPI `TestClient` with `get_db` overridden to SQLite
- `db_session` — raw SQLAlchemy session against SQLite in-memory DB

Do not use `mock_db` in integration tests — the point is to use a real DB session.

---

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| Using `mock_db` instead of real SQLite | Use the `client` or `db_session` fixture |
| Not testing 404 paths | Add a test for every endpoint that accepts an ID |
| Sharing state between tests via class attributes | Each test creates its own resource via `client.post` |
| Testing against `/api/...` without checking the router prefix | Verify the prefix in `router.py` before writing the URL |
