Generate a new FastAPI route module inside `backend/services/backend_orchestrator/routes/` based on the following description:

"$ARGUMENTS"
---

## Step 1 — Derive names from the description

From the description above, decide:

- **`<module_name>`** — snake_case directory name (e.g. `user_profiles`, `order_items`)
- **`<PascalName>`** — PascalCase prefix for classes (e.g. `UserProfile`, `OrderItem`)
- **`<OrmModel>`** — PascalCase name for the SQLAlchemy ORM model (usually the singular entity, e.g. `UserProfile`)
- **`<table_name>`** — snake_case SQL table name (e.g. `user_profiles`)
- **`<url_prefix>`** — URL path prefix for the APIRouter (e.g. `/user-profiles`)
- **`<tag>`** — OpenAPI tag string (e.g. `"user-profiles"`)

Think carefully about what fields the entity needs. Every field you put in the Pydantic models must also exist in the SQLAlchemy ORM model — they must stay in sync.

---

## Step 2 — Bootstrap missing lib files

Check which of the following files already exist. **Only create the ones that are missing** — never overwrite an existing file.

### `backend/libs/common/config.py` (create if missing)

```python
"""Shared configuration for all backend services."""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Application configuration loaded from environment variables / .env file."""

    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/app_db"

    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 60 * 24

    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    log_level: str = "INFO"

    openai_api_key: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parents[2] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (reads .env once per process)."""
    return Settings()
```

### `backend/libs/common/exceptions.py` (create if missing)

```python
"""Shared exception types used across all services."""


class ConfigurationError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


class AuthorizationError(RuntimeError):
    """Raised when a caller does not have adequate permissions."""


class NotFoundError(RuntimeError):
    """Raised when a requested resource does not exist."""


class DatabaseError(RuntimeError):
    """Raised when a database operation fails."""
```

### `backend/libs/log_utils/logger.py` (create if missing)

```python
"""Centralised structured logger for all backend services."""

from __future__ import annotations

import logging
from typing import Optional

from libs.common.config import get_settings

_LOGGER: Optional[logging.Logger] = None


def configure_logging() -> logging.Logger:
    """Configure and return a cached application logger."""
    global _LOGGER  # noqa: PLW0603
    if _LOGGER is not None:
        return _LOGGER

    settings = get_settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(levelname)s [%(name)s] %(message)s",
    )
    _LOGGER = logging.getLogger("app")
    _LOGGER.setLevel(settings.log_level)
    return _LOGGER
```

### `backend/libs/db_management/session.py` (create if missing)

```python
"""Database session factory shared across all services."""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from libs.common.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.database_url,
    future=True,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    pool_recycle=3600,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

Base = declarative_base()


def get_db() -> Iterator[Session]:
    """FastAPI dependency — yields a database session and closes it on exit."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### `backend/libs/db_management/models.py` — add the ORM model for this endpoint

- **If `models.py` does not exist**, create it with the file header below, then append the ORM model for this endpoint.
- **If `models.py` already exists**, read its current contents and append the new ORM model class at the end. Do not remove or modify any existing content.

**File header** (only write this when creating a new file):

```python
"""SQLAlchemy ORM models shared across all services.

Add new models here as you create route modules. Run an Alembic migration
after each change:

    alembic -c services/db_management/alembic.ini revision --autogenerate -m "description"
    alembic -c services/db_management/alembic.ini upgrade head
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text, Float, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from libs.db_management.session import Base
```

**ORM model to append** — generate a real SQLAlchemy model class based on the description. Every field in the Pydantic response/create models must have a corresponding column here. Always include `id`, `created_at`, and `updated_at`. Example shape:

```python
class <OrmModel>(Base):
    """ORM model for the <table_name> table."""

    __tablename__ = "<table_name>"

    id = Column(Integer, primary_key=True, index=True)
    # Add domain-specific columns here — match every field in the Pydantic models.
    # e.g.:
    # name = Column(String(255), nullable=False)
    # description = Column(Text, nullable=True)
    # is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
```

Replace the example comments with real columns. Column names and types must match the Pydantic model fields exactly.

---

## Step 3 — Create the route directory

Create the following five files. If this module owns auth/credential concerns (login, tokens, password hashing), create `security.py` instead of `service.py` with the business logic — everything else about the module's shape (router/models/repository/README) stays the same.

### `backend/services/backend_orchestrator/routes/<module_name>/__init__.py`

```python
"""<PascalName> package — <one-line description>."""

from .router import router

__all__ = ["router"]
```

### `backend/services/backend_orchestrator/routes/<module_name>/models.py`

```python
"""Pydantic models for the <module_name> module."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class <PascalName>Base(BaseModel):
    # Real domain fields — must match columns in the ORM model above.


class <PascalName>Create(<PascalName>Base):
    """Request body for creating a new <PascalName>."""


class <PascalName>Update(BaseModel):
    """Request body for partially updating a <PascalName> (all fields optional)."""
    # Mirror <PascalName>Base but make every field Optional.


class <PascalName>Response(<PascalName>Base):
    """Response model returned from the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
```

Fill in real fields. Never leave placeholder comments in the generated file.

### `backend/services/backend_orchestrator/routes/<module_name>/repository.py`

```python
"""DB access layer for the <module_name> module."""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from libs.db_management import models
from .models import <PascalName>Create, <PascalName>Update


class <PascalName>Repository:
    """All database operations for the <module_name> feature."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_all(self) -> list[models.<OrmModel>]:
        """Return all <OrmModel> records."""
        return self._db.query(models.<OrmModel>).all()

    def get_by_id(self, record_id: int) -> Optional[models.<OrmModel>]:
        """Return a single <OrmModel> by primary key, or None."""
        return self._db.get(models.<OrmModel>, record_id)

    def create(self, payload: <PascalName>Create) -> models.<OrmModel>:
        """Insert a new <OrmModel> row and return it."""
        record = models.<OrmModel>(**payload.model_dump())
        self._db.add(record)
        self._db.commit()
        self._db.refresh(record)
        return record

    def update(self, record: models.<OrmModel>, payload: <PascalName>Update) -> models.<OrmModel>:
        """Apply a partial update to an existing record."""
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(record, field, value)
        self._db.commit()
        self._db.refresh(record)
        return record

    def delete(self, record: models.<OrmModel>) -> None:
        """Delete a record from the database."""
        self._db.delete(record)
        self._db.commit()
```

### `backend/services/backend_orchestrator/routes/<module_name>/router.py`

```python
"""<PascalName> route handlers."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from libs.db_management.session import get_db
from .models import <PascalName>Create, <PascalName>Response, <PascalName>Update
from .repository import <PascalName>Repository

logger = logging.getLogger(__name__)

router = APIRouter(prefix="<url_prefix>", tags=["<tag>"])

DbSession = Annotated[Session, Depends(get_db)]

# ---------------------------------------------------------------------------
# Error constants
# ---------------------------------------------------------------------------

NOT_FOUND_MSG = "<PascalName> not found."
_404 = {404: {"description": NOT_FOUND_MSG}}


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/", response_model=list[<PascalName>Response])
def list_all(db: DbSession) -> list:
    """Return all <PascalName> records."""
    logger.info("<module_name>.list_all")
    return <PascalName>Repository(db).get_all()


@router.get("/{record_id}", response_model=<PascalName>Response, responses=_404)
def get_one(record_id: int, db: DbSession) -> object:
    """Return a single <PascalName> by ID."""
    logger.info(f"<module_name>.get_one id={record_id}")
    record = <PascalName>Repository(db).get_by_id(record_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND_MSG)
    return record


@router.post("/", response_model=<PascalName>Response, status_code=status.HTTP_201_CREATED)
def create(payload: <PascalName>Create, db: DbSession) -> object:
    """Create a new <PascalName>."""
    logger.info(f"<module_name>.create")
    return <PascalName>Repository(db).create(payload)


@router.patch("/{record_id}", response_model=<PascalName>Response, responses=_404)
def update(record_id: int, payload: <PascalName>Update, db: DbSession) -> object:
    """Partially update an existing <PascalName>."""
    logger.info(f"<module_name>.update id={record_id}")
    repo = <PascalName>Repository(db)
    record = repo.get_by_id(record_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND_MSG)
    return repo.update(record, payload)


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT, responses=_404)
def delete(record_id: int, db: DbSession) -> None:
    """Delete a <PascalName> by ID."""
    logger.info(f"<module_name>.delete id={record_id}")
    repo = <PascalName>Repository(db)
    record = repo.get_by_id(record_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND_MSG)
    repo.delete(record)
```

Adapt endpoints as the domain requires — remove or add methods based on what makes sense for the described feature.

### `backend/services/backend_orchestrator/routes/<module_name>/README.md`

Generate a README that exactly follows this structure. Fill every section with real content from the files above — no placeholder text in the output.

```markdown
# <module_name>/

<One-sentence description of what this module does and why it exists.>

## Module Structure

```text
<module_name>/
├── __init__.py      # Exports router
├── models.py        # <list the actual Pydantic class names>
├── repository.py    # <PascalName>Repository — <list actual method names>
├── router.py        # <list HTTP methods and paths>
└── README.md
```

## Architecture

```mermaid
graph TD
    R[router.py] -->|"<PascalName>Repository(db)"| Repo[repository.py]
    R --> M[models.py<br/><list Pydantic model names>]
    Repo --> DB[(PostgreSQL<br/><table_name>)]
    Repo --> ORM[libs/db_management/models.py<br/><OrmModel>]
```

## SOLID Principles

| Principle | How Applied |
|-----------|-------------|
| **SRP** | `repository.py` owns all DB mutations; `router.py` owns HTTP routing |
| **OCP** | New fields → add to `<PascalName>Base`; handler unchanged |
| **ISP** | `DbSession` is a focused `Annotated` alias — no mega-dependency |
| **DIP** | Handler depends on `<PascalName>Repository` abstraction, never raw `db.query(...)` |

## API Reference

| Method | Path | Auth | Response | Description |
|--------|------|------|----------|-------------|
<one row per endpoint — real method, path, auth, response model, description>

<For each endpoint add a sub-section with example request/response JSON.>

## Data Flow

```mermaid
sequenceDiagram
    participant Client
    participant R as router.py
    participant Repo as <PascalName>Repository
    participant DB as PostgreSQL

    <sequence diagram for the POST create flow>
```

## Key Classes

### `repository.py` — `<PascalName>Repository`

| Method | Returns | Description |
|--------|---------|-------------|
<one row per method in repository.py>

### ORM Model — `libs/db_management/models.py`

| Column | Type | Description |
|--------|------|-------------|
<one row per column in the ORM model>
```

---

## Step 4 — Register the new router in the aggregator

Read `backend/services/backend_orchestrator/router.py`, then edit it to add:

1. Import (maintain alphabetical order with existing imports):

   ```python
   from services.backend_orchestrator.routes import <module_name>
   ```

2. Include call (append after existing `include_router` calls):

   ```python
   api_router.include_router(<module_name>.router)
   ```

Do **not** touch any other line in that file.

---

## Step 5 — Confirm

Print a short summary:

- Which lib files were created vs already existed
- The ORM model class and columns added to `libs/db_management/models.py`
- The five route files created under `routes/<module_name>/`
- The lines added to `backend/services/backend_orchestrator/router.py`
- Next step: run `alembic revision --autogenerate -m "<module_name>"` and `upgrade head` to create the table
