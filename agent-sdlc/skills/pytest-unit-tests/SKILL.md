---
name: pytest-tests
description: >
  [v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc]
  Generates pytest test cases for this FastAPI + SQLAlchemy project.
  Covers all four test types — unit, integration, component, and e2e — each in
  its own directory under backend/tests/.
  Trigger when: user asks to "write tests", "add tests", "generate test cases",
  "add coverage", or "test this file/route/service". Also trigger automatically
  when this skill is referenced from api-designer or any feature skill, so that
  every new API or feature ships with tests.
  Can be invoked directly or embedded in other skill workflows via the instruction:
  "Run the pytest-tests skill to generate [test-type] tests for [target]."
user-invocable: true
allowed-tools: Read, Write, Edit, Grep, Glob, Bash
---

# pytest-tests

Generates pytest test suites for the backend Python codebase. Supports four test
types, each living in its own directory under `backend/tests/`.

## When this runs — user phrasing

| User says… | Action |
|------------|--------|
| "/pytest-unit-tests" | invoke directly |
| "write tests / add coverage for `backend/app/services/foo.py`" | generate unit tests for that target |
| "test this route/service" | generate the appropriate test type under `backend/tests/` |

> **For other skills referencing this one:** At the end of your workflow, add the
> instruction: *"Now run the pytest-tests skill — generate [unit|integration|component|e2e]
> tests for the module(s) just created."* This skill handles everything from that point.

---

## Test directory layout

```text
backend/
└── tests/
    ├── conftest.py          # shared fixtures (mock_db, test client, DB session)
    ├── unit/                # isolated tests — all I/O mocked
    │   ├── libs/
    │   └── services/
    ├── integration/         # real SQLite DB + TestClient — full request→DB flow
    │   └── routes/
    ├── component/           # single service in isolation — external HTTP mocked
    │   └── services/
    └── e2e/                 # full stack — runs against deployed/docker environment
        └── api/
```

> **Import path rule:** PYTHONPATH is `backend/` — never use the `backend.` prefix.
> - Correct: `from libs.common.config import get_settings`
> - Wrong:   `from backend.libs.common.config import get_settings`
> - Same rule applies to mock target strings.

---

## Step 1 — Identify the target and test type

If the user did not specify a test type, choose based on the target:

| Target | Default test type |
|--------|-------------------|
| `libs/` module (config, logger, exceptions, session, models) | **unit** |
| `routes/*/repository.py` | **unit** |
| `routes/*/router.py` (HTTP handlers) | **integration** |
| Full Lambda service (`backend_orchestrator`, `db_management`) | **component** |
| Critical user flow across multiple services | **e2e** |

If the user explicitly names a type, use that instead.

---

## Step 2 — Read the source

Read the target file(s) fully before writing any test:

```bash
cat <target_file>
```

Note every public function, what it imports (mock targets), what it raises (error paths),
and what it returns (assertions).

Check for existing tests first — never overwrite without reading them:

```bash
find backend/tests -name "test_*.py" 2>/dev/null | xargs -r grep -l "<module_name>" 2>/dev/null
```

---

## Step 3 — Load the reference file for the chosen test type

Read the appropriate file and follow it exactly:

| Test type | Reference file |
|-----------|----------------|
| Unit | `references/unit-tests.md` |
| Integration | `references/integration-tests.md` |
| Component | `references/component-tests.md` |
| E2E | `references/e2e-tests.md` |

Also read `references/patterns.md` for project-specific SQLAlchemy and pydantic-settings
mock snippets — use these directly rather than inventing your own mock setup.

---

## Step 4 — Ensure shared infrastructure exists

### `backend/tests/conftest.py` (create if missing)

```python
import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from libs.db_management.session import Base, get_db
from services.backend_orchestrator.server import create_app

# ── Shared mock DB session (unit tests) ──────────────────────────────────────

@pytest.fixture
def mock_db():
    db = MagicMock()
    db.add = MagicMock()
    db.commit = MagicMock()
    db.refresh = MagicMock()
    db.delete = MagicMock()
    db.rollback = MagicMock()
    return db


# ── Real SQLite in-memory DB (integration / component tests) ─────────────────

TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(test_engine):
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    session = TestingSession()
    yield session
    session.rollback()
    session.close()


@pytest.fixture(scope="function")
def client(db_session):
    app = create_app()

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
```

### `backend/requirements-dev.txt` (create if missing)

```text
pytest
pytest-mock
pytest-asyncio
pytest-cov
httpx
```

### `backend/pyproject.toml` (create if missing, place in `backend/`)

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
addopts = ["-ra", "-q", "--strict-markers", "--strict-config"]
markers = [
    "unit: fast isolated tests — no DB or network",
    "integration: tests using real in-memory DB and TestClient",
    "component: single-service tests with external services mocked",
    "e2e: full-stack tests against a running environment",
    "slow: tests that take more than 2 seconds",
]

[tool.coverage.run]
source = ["libs", "services"]
branch = true

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "if TYPE_CHECKING:",
    "raise NotImplementedError",
]
```

---

## Step 5 — Run and verify

```bash
cd backend

# Run all tests
pytest tests/ -v

# Run by type
pytest tests/unit/ -v -m unit
pytest tests/integration/ -v -m integration
pytest tests/component/ -v -m component
pytest tests/e2e/ -v -m e2e

# Coverage report
pytest tests/unit tests/integration --cov --cov-report=term-missing
```

All tests must pass before reporting done. Fix failures before marking complete.

---

## Universal quality checklist

Regardless of test type, every test file must satisfy:

- [ ] AAA blocks labelled (`# Arrange`, `# Act`, `# Assert`) in every test
- [ ] Test names follow `test_<what>_<condition>_<expected_outcome>`
- [ ] Every `raise` in the source has a corresponding test
- [ ] No test depends on another test's state
- [ ] All new test directories have `__init__.py`
- [ ] `pytest tests/ -v` passes with zero failures
- [ ] Correct `@pytest.mark.<type>` decorator on each test
