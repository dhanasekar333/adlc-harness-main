# Unit Tests Reference

Unit tests verify individual functions and methods in complete isolation.
Every external dependency — database, filesystem, HTTP — is mocked.

**Directory:** `backend/tests/unit/`
**Mirror source path:** `libs/common/config.py` → `tests/unit/libs/test_config.py`

---

## When to write unit tests

- Any module in `backend/libs/` (config, logger, exceptions, session, models)
- `routes/*/repository.py` — CRUD methods against SQLAlchemy session
- `services/db_management/migrations.py` — schema helpers
- Pure utility functions with no side effects

---

## File template

```python
"""Unit tests for <module_path>."""

import pytest
from unittest.mock import MagicMock, patch


@pytest.mark.unit
class Test<ClassName>:
    """Group tests by the class or function under test."""

    def test_<method>_<scenario>_<expected>(self, ...):
        # Arrange
        ...

        # Act
        result = ...

        # Assert
        assert result == ...
```

---

## Key patterns

### Repository (SQLAlchemy session)

Use the `mock_db` fixture from `conftest.py`. See `patterns.md` for full snippets.

```python
@pytest.mark.unit
class TestMyRepository:

    @pytest.fixture
    def repo(self, mock_db):
        from services.backend_orchestrator.routes.my_module.repository import MyRepository
        return MyRepository(mock_db)

    def test_get_all_returns_all_records(self, repo, mock_db):
        # Arrange
        mock_db.query.return_value.all.return_value = [MagicMock(), MagicMock()]

        # Act
        result = repo.get_all()

        # Assert
        assert len(result) == 2

    def test_create_adds_commits_and_refreshes(self, repo, mock_db):
        # Arrange
        from services.backend_orchestrator.routes.my_module.models import MyCreate
        payload = MyCreate(field="value")

        # Act
        repo.create(payload)

        # Assert
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()
```

### lru_cache functions (get_settings, configure_logging)

Always call `.cache_clear()` in `teardown_method` to prevent state leaking between tests.

```python
@pytest.mark.unit
class TestGetSettings:

    def teardown_method(self):
        from libs.common.config import get_settings
        get_settings.cache_clear()

    def test_returns_same_instance_on_repeated_calls(self):
        # Arrange
        from libs.common.config import get_settings

        # Act
        first = get_settings()
        second = get_settings()

        # Assert
        assert first is second

    def test_env_override_reflected(self, monkeypatch):
        # Arrange
        from libs.common.config import get_settings
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")

        # Act
        settings = get_settings()

        # Assert
        assert settings.log_level == "DEBUG"
```

### Mocking rules

- Use `mocker.patch()` (pytest-mock) over `with patch(...)` — cleaner syntax.
- Mock at the **import site**, not the definition:
  - `migrations.py` does `from libs.db_management.session import engine`
  - Mock: `"services.db_management.migrations.engine"` ✅
  - Not: `"libs.db_management.session.engine"` ❌

### Parametrize for multiple inputs

```python
@pytest.mark.unit
@pytest.mark.parametrize("value,expected", [
    ("valid@example.com", True),
    ("",                  False),
    (None,                False),
])
def test_email_validation(value, expected):
    # Arrange + Act + Assert
    from libs.common.validators import is_valid_email
    assert is_valid_email(value) == expected
```

---

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| `from backend.libs...` import | Remove `backend.` prefix |
| Mocking at definition site | Mock at the import site in the module under test |
| No `cache_clear()` in teardown | Add `teardown_method` that calls `cache_clear()` |
| Test passes even if implementation deleted | Strengthen assertion or add `assert_called` checks |
