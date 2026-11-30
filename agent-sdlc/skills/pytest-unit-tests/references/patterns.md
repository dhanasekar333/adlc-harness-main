# Project-Specific Mock Patterns

Ready-made snippets for the common mocking scenarios in this codebase.
Copy and adapt — do not paste without reading the source file first.

---

## SQLAlchemy Session (Repository tests)

The `mock_db` fixture in `conftest.py` covers the standard session interface.
Use it for any class that takes `db: Session` as a constructor argument.

```python
from services.backend_orchestrator.routes.my_module.repository import MyRepository
from services.backend_orchestrator.routes.my_module.models import MyCreate, MyUpdate


class TestMyRepository:

    @pytest.fixture
    def repo(self, mock_db):
        return MyRepository(mock_db)

    # --- get_all ---

    def test_get_all_returns_all_records(self, repo, mock_db):
        # Arrange
        mock_records = [MagicMock(), MagicMock()]
        mock_db.query.return_value.all.return_value = mock_records

        # Act
        result = repo.get_all()

        # Assert
        assert result == mock_records
        mock_db.query.assert_called_once()

    # --- get_by_id ---

    def test_get_by_id_returns_record_when_found(self, repo, mock_db):
        # Arrange
        mock_record = MagicMock()
        mock_db.get.return_value = mock_record

        # Act
        result = repo.get_by_id(1)

        # Assert
        assert result is mock_record

    def test_get_by_id_returns_none_when_not_found(self, repo, mock_db):
        # Arrange
        mock_db.get.return_value = None

        # Act
        result = repo.get_by_id(999)

        # Assert
        assert result is None

    # --- create ---

    def test_create_adds_commits_and_refreshes(self, repo, mock_db):
        # Arrange
        payload = MyCreate(field="value")  # use real fields

        # Act
        repo.create(payload)

        # Assert
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()

    # --- update ---

    def test_update_applies_changes_and_commits(self, repo, mock_db):
        # Arrange
        mock_record = MagicMock()
        payload = MyUpdate(field="new_value")

        # Act
        repo.update(mock_record, payload)

        # Assert
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()

    # --- delete ---

    def test_delete_removes_record_and_commits(self, repo, mock_db):
        # Arrange
        mock_record = MagicMock()

        # Act
        repo.delete(mock_record)

        # Assert
        mock_db.delete.assert_called_once_with(mock_record)
        mock_db.commit.assert_called_once()
```

---

## pydantic-settings / lru_cache (Config tests)

`get_settings()` is cached with `@lru_cache`. Always clear it in teardown
or the mock leaks into other tests.

```python
from libs.common.config import get_settings


class TestGetSettings:

    def teardown_method(self):
        get_settings.cache_clear()

    def test_returns_settings_instance(self):
        # Arrange + Act
        settings = get_settings()

        # Assert
        assert settings is not None
        assert isinstance(settings.database_url, str)

    def test_returns_same_instance_on_repeated_calls(self):
        # Arrange + Act
        first = get_settings()
        second = get_settings()

        # Assert
        assert first is second

    def test_loads_env_override(self, monkeypatch):
        # Arrange
        monkeypatch.setenv("DATABASE_URL", "postgresql://test:test@localhost/testdb")

        # Act
        settings = get_settings()

        # Assert
        assert settings.database_url == "postgresql://test:test@localhost/testdb"
```

---

## SQLAlchemy Engine (Migrations tests)

`migrations.py` uses `engine` directly. Mock at the import site.

```python
from unittest.mock import MagicMock, patch, mock_open
from services.db_management.migrations import apply_schema_from_sql, drop_all_tables


class TestApplySchemaFromSql:

    def test_executes_sql_from_schema_file(self, mocker):
        # Arrange
        mock_engine = mocker.patch("services.db_management.migrations.engine")
        mock_conn = MagicMock()
        mock_engine.begin.return_value.__enter__ = MagicMock(return_value=mock_conn)
        mock_engine.begin.return_value.__exit__ = MagicMock(return_value=False)
        mocker.patch(
            "builtins.open",
            mock_open(read_data="CREATE TABLE foo (id INT);")
        )
        mocker.patch("services.db_management.migrations._schema_path",
                     return_value=MagicMock(exists=lambda: True,
                                            read_text=lambda encoding: "CREATE TABLE foo (id INT);"))

        # Act
        apply_schema_from_sql()

        # Assert
        mock_conn.execute.assert_called_once()

    def test_raises_file_not_found_when_schema_missing(self, mocker):
        # Arrange
        mocker.patch("services.db_management.migrations._schema_path",
                     return_value=MagicMock(exists=lambda: False))

        # Act + Assert
        with pytest.raises(FileNotFoundError, match="schema.sql not found"):
            apply_schema_from_sql()


class TestDropAllTables:

    def test_drops_all_tables(self, mocker):
        # Arrange
        mock_base = mocker.patch("services.db_management.migrations.Base")

        # Act
        drop_all_tables()

        # Assert
        mock_base.metadata.drop_all.assert_called_once()
```

---

## Logger (configure_logging tests)

The logger uses a global `_LOGGER` sentinel. Reset it between tests.

```python
import libs.log_utils.logger as logger_module
from libs.log_utils.logger import configure_logging


class TestConfigureLogging:

    def setup_method(self):
        logger_module._LOGGER = None  # reset singleton before each test

    def test_returns_logger_instance(self):
        # Act
        result = configure_logging()

        # Assert
        assert result is not None
        assert result.name == "app"

    def test_returns_same_instance_on_repeated_calls(self):
        # Act
        first = configure_logging()
        second = configure_logging()

        # Assert
        assert first is second

    def test_respects_log_level_from_settings(self, mocker):
        # Arrange
        mock_settings = mocker.patch("libs.log_utils.logger.get_settings")
        mock_settings.return_value.log_level = "DEBUG"

        # Act
        result = configure_logging()

        # Assert
        import logging
        assert result.level == logging.DEBUG
```

---

## Custom Exceptions (exceptions tests)

Simple but worth having — confirms the exception hierarchy is correct.

```python
from libs.common.exceptions import (
    ConfigurationError, AuthorizationError, NotFoundError, DatabaseError
)


class TestExceptionHierarchy:

    def test_configuration_error_is_runtime_error(self):
        assert issubclass(ConfigurationError, RuntimeError)

    def test_authorization_error_is_runtime_error(self):
        assert issubclass(AuthorizationError, RuntimeError)

    def test_not_found_error_is_runtime_error(self):
        assert issubclass(NotFoundError, RuntimeError)

    def test_database_error_is_runtime_error(self):
        assert issubclass(DatabaseError, RuntimeError)

    def test_configuration_error_can_be_raised_with_message(self):
        with pytest.raises(ConfigurationError, match="missing key"):
            raise ConfigurationError("missing key")
```
