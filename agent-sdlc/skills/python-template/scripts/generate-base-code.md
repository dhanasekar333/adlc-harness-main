Generate the base backend project structure for a Python/FastAPI microservices project hosted on AWS Lambda.

The project name is: $ARGUMENTS (use "my_project" if no argument is provided)

Create the following directory tree relative to the current working directory. Use the Write tool to create each file.

---

## Directory structure to create

```bash
template.yaml
backend/
├── libs/
│   ├── __init__.py
│   ├── README.md
│   ├── common/
│   │   ├── __init__.py
│   │   ├── README.md
│   │   ├── config.py
│   │   └── exceptions.py
│   ├── db_management/
│   │   ├── __init__.py
│   │   ├── README.md
│   │   ├── models.py
│   │   └── session.py
│   └── log_utils/
│       ├── __init__.py
│       ├── README.md
│       └── logger.py
└── services/
    ├── __init__.py
    ├── README.md
    ├── backend_orchestrator/
    │   ├── __init__.py
    │   ├── README.md
    │   ├── CLAUDE.md
    │   ├── copilot-instructions.md
    │   ├── Dockerfile
    │   ├── server.py
    │   ├── router.py
    │   ├── lambda_function.py
    │   ├── requirements.in
    │   ├── requirements.txt
    │   └── routes/
    │       ├── __init__.py
    │       └── README.md
    └── db_management/
        ├── __init__.py
        ├── __alembic/
        │   ├── __init__.py
        │   ├── env.py
        │   ├── versions/
        │   └── script.py.mako
        ├── README.md
        ├── alembic.ini
        ├── server.py
        ├── migrations.py
        ├── router.py
        ├── lambda_function.py
        ├── requirements.in
        └── requirements.txt
```

---

## Empty `__init__.py` files

Create all of the following as empty files (0 bytes):

- `backend/libs/__init__.py`
- `backend/libs/common/__init__.py`
- `backend/libs/db_management/__init__.py`
- `backend/libs/log_utils/__init__.py`
- `backend/services/__init__.py`
- `backend/services/backend_orchestrator/__init__.py`
- `backend/services/backend_orchestrator/routes/__init__.py`
- `backend/services/db_management/__init__.py`
- `backend/services/db_management/__alembic/__init__.py`

Create the following as README files with the content given (not empty):

- `backend/services/backend_orchestrator/routes/README.md` — see the README files section below.

---

## libs files

### `backend/libs/common/config.py`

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

    # Database
    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/app_db"

    # Auth
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 60 * 24  # 24 hours

    # CORS
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Logging
    log_level: str = "INFO"

    # Optional integrations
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

### `backend/libs/common/exceptions.py`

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

### `backend/libs/db_management/session.py`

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

### `backend/libs/db_management/models.py`

```python
"""SQLAlchemy ORM models shared across all services.

Add new models here as you create route modules. Run an Alembic migration
after each change:

    alembic -c services/db_management/alembic.ini revision --autogenerate -m "description"
    alembic -c services/db_management/alembic.ini upgrade head
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Integer, String
from sqlalchemy.sql import func

from libs.db_management.session import Base


# ---------------------------------------------------------------------------
# Add your ORM models below. Each model must extend Base.
# ---------------------------------------------------------------------------
```

### `backend/libs/log_utils/logger.py`

```python
"""Centralised structured logger for all backend services."""

from __future__ import annotations

import logging
from typing import Optional

from libs.common.config import get_settings

_LOGGER: Optional[logging.Logger] = None


def configure_logging() -> logging.Logger:
    """Configure and return a cached application logger.

    Safe to call multiple times — only configures once per process.
    """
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

---

## README files

### `backend/libs/README.md`

```markdown
# libs

Shared Python libraries used across all backend services.

| Package | Purpose |
|---|---|
| `common` | Shared config (`get_settings`), utilities, and custom exceptions |
| `db_management` | SQLAlchemy ORM models (`models.py`), session factory, and `get_db` dependency |
| `log_utils` | Centralised structured logger (`configure_logging`) used by every service |

## Usage

```python
from libs.common.config import get_settings
from libs.common.exceptions import NotFoundError
from libs.db_management.session import get_db, Base
from libs.db_management import models
from libs.log_utils.logger import configure_logging
```

### `backend/libs/common/README.md`

```markdown
# libs/common

Shared utilities and cross-cutting concerns for all backend services.

## Files

| File | Description |
|---|---|
| `config.py` | Pydantic `Settings` class — loads env vars from `.env` via `get_settings()` |
| `exceptions.py` | Shared exception classes (`NotFoundError`, `AuthorizationError`, etc.) |

## Configuration

Copy `.env.example` to `.env` and fill in values:

```bash
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/app_db
JWT_SECRET=your-secret-here
LOG_LEVEL=INFO
```

All settings are accessible via:

```python
from libs.common.config import get_settings
settings = get_settings()
print(settings.database_url)
```

### `backend/libs/db_management/README.md`

```markdown
# libs/db_management

SQLAlchemy ORM layer — models, session factory, and `get_db` dependency shared by all services.

## Files

| File | Description |
|---|---|
| `session.py` | Engine creation, `SessionLocal`, `Base`, and the `get_db` FastAPI dependency |
| `models.py` | All SQLAlchemy ORM model definitions (extend `Base`) |

## Adding a Model

1. Define the class in `models.py` extending `Base`
2. Generate and apply a migration:

```bash
# From backend/
alembic -c services/db_management/alembic.ini revision --autogenerate -m "add_my_model"
alembic -c services/db_management/alembic.ini upgrade head
```

> **Never edit existing migration files.** Always generate a new revision.

## Usage

```python
from libs.db_management.session import get_db, Base
from libs.db_management import models
```

### `backend/libs/log_utils/README.md`

```markdown
# libs/log_utils

Centralised structured logger for all backend services.

## Files

| File | Description |
|---|---|
| `logger.py` | `configure_logging()` — configures and returns a cached `logging.Logger` |

## Usage

```python
from libs.log_utils.logger import configure_logging

logger = configure_logging()
logger.info("event occurred", extra={"key": "value"})
```

Or use the standard pattern inside a module:

```python
import logging
logger = logging.getLogger(__name__)
```

### `backend/services/README.md`

```markdown
# services

Independently deployable FastAPI microservices, each hosted as an AWS Lambda function.

| Service | Description |
|---|---|
| `backend_orchestrator` | Main API — all application endpoints live here |
| `db_management` | Database migration runner and schema management |

## Running locally

```bash
uvicorn services.backend_orchestrator.server:app --reload --port 9000
uvicorn services.db_management.server:app --reload --port 9001
```

### `backend/services/backend_orchestrator/README.md`

```markdown
# services/backend_orchestrator

The primary FastAPI service. Hosts all application endpoints, deployed as an AWS Lambda function.

## Entry Points

| File | Description |
|---|---|
| `server.py` | FastAPI app factory — CORS config and health endpoint |
| `router.py` | Mounts all route modules under `/api` |

## Routes

| Package | Prefix | Description |
|---|---|---|
| *(none yet)* | — | Add route modules with `/generate-endpoint` |

## Adding a Route

```bash
/generate-endpoint <brief description of the feature>
```

## Running

```bash
uvicorn services.backend_orchestrator.server:app --reload --port 9000
```

## Environment Variables

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `JWT_SECRET` | Secret for signing JWTs |

### `backend/services/backend_orchestrator/routes/README.md`

```markdown
# routes/

One package per feature. Each package owns its own `router.py`, `models.py` (Pydantic), `repository.py`, and either `service.py` or `security.py` — see `reference/SKILL.md` for the full convention.

| Package | Description |
|---|---|
| *(none yet)* | Add route modules with `/generate-endpoint` |
```

### `backend/services/backend_orchestrator/CLAUDE.md`

```markdown
# CLAUDE.md — services/backend_orchestrator

Read `agent-sdlc/skills/python-template/reference/SKILL.md` for the conventions this service follows before editing anything here.

| Path | Purpose |
|---|---|
| `server.py` | FastAPI app factory |
| `router.py` | Mounts all route modules |
| `routes/` | One package per feature |
```

### `backend/services/backend_orchestrator/copilot-instructions.md`

```markdown
# GitHub Copilot instructions — services/backend_orchestrator

Before suggesting code in this directory, read `agent-sdlc/skills/python-template/reference/SKILL.md` for the project's FastAPI/SQLAlchemy conventions.

| Path | Purpose |
|---|---|
| `server.py` | FastAPI app factory |
| `router.py` | Mounts all route modules |
| `routes/` | One package per feature |
```

### `backend/services/db_management/README.md`

```markdown
# services/db_management

Database migration service. Handles schema creation, versioning, and upgrades.

## Files

| File | Description |
|---|---|
| `server.py` | Minimal FastAPI app with a `/db/migrations` trigger endpoint |
| `router.py` | Route for the migration trigger |

## Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/db/health` | Health check |
| `POST` | `/db/migrations` | Trigger pending migrations (stub — implement after adding Alembic) |

## Common Commands

```bash
# Apply all pending migrations
alembic -c services/db_management/alembic.ini upgrade head

# Generate a new migration after editing models.py
alembic -c services/db_management/alembic.ini revision --autogenerate -m "description"

# Show current revision
alembic -c services/db_management/alembic.ini current
```

> **Never edit existing migration files.** Always generate a new revision.

## Running

```bash
uvicorn services.db_management.server:app --reload --port 9002
```

---

## Service Python files

### `backend/services/backend_orchestrator/server.py`

```python
"""FastAPI application factory for the backend orchestrator service."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from libs.common.config import get_settings
from libs.log_utils.logger import configure_logging

from .router import api_router

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()

    app = FastAPI(title="Backend Orchestrator", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router)

    @app.get("/health")
    def healthcheck():
        return {"status": "ok"}

    return app


app = create_app()
```

### `backend/services/backend_orchestrator/router.py`

```python
"""Router aggregator for the backend orchestrator service."""

from fastapi import APIRouter

api_router = APIRouter(prefix="/api")

# Register route modules here as you add them, e.g.:
# from services.backend_orchestrator.routes import my_feature
# api_router.include_router(my_feature.router)
```

### `backend/services/db_management/lambda_function.py`

```python
"""Lambda entrypoint for DB management."""

from mangum import Mangum
from services.db_management.server import create_app

app = create_app()
environment = os.environ.get("ENVIRONMENT", "dev")
handler = Mangum(app, api_gateway_base_path=f"/{environment}")
```

### `backend/services/db_management/server.py`

```python
"""Application factory for DB management endpoints."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from libs.common.config import get_settings
from libs.log_utils.logger import configure_logging

from .router import router


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()

    app = FastAPI(title="Developer Growth DB Management", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()

```

### `backend/services/db_management/router.py`

```python
"""DB management service routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from libs.db_management.session import get_db
from sqlalchemy import text
from sqlalchemy.orm import Session

from .migrations import apply_schema_from_sql

router = APIRouter(prefix="/db", tags=["db-management"])


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@router.post("/migrations", status_code=status.HTTP_202_ACCEPTED)
def run_migrations() -> dict[str, str]:
    try:
        apply_schema_from_sql()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc
    return {"status": "applied"}

```

### `backend/services/db_management/migrations.py`

```python
"""Lightweight helpers for schema migrations without requiring Alembic at runtime."""

import os
from pathlib import Path

from libs.db_management.session import Base, engine
from sqlalchemy import text

ROOT_DIR = Path(__file__).resolve().parents[2]


def _schema_path() -> Path:
    override = os.getenv("SCHEMA_SQL_PATH")
    return Path(override) if override else ROOT_DIR / "schema.sql"


def apply_schema_from_sql() -> None:
    """Apply the ``schema.sql`` file if it exists."""

    schema_file = _schema_path()
    if not schema_file.exists():
        raise FileNotFoundError(f"schema.sql not found at {schema_file}")

    sql = schema_file.read_text(encoding="utf-8")
    with engine.begin() as connection:
        connection.execute(text(sql))


def drop_all_tables() -> None:
    """Drop every table defined in the SQLAlchemy metadata."""

    Base.metadata.drop_all(bind=engine)
```

### `backend/services/backend_orchestrator/Dockerfile`

```dockerfile
FROM --platform=linux/amd64 public.ecr.aws/lambda/python:3.11

# Install dependencies (paths relative to DockerContext: backend/)
COPY services/backend_orchestrator/requirements.in ./
RUN pip install --no-cache-dir -r requirements.in

# Copy shared libs (importable as top-level packages via PYTHONPATH)
COPY libs/ ${LAMBDA_TASK_ROOT}/libs/

# Copy service code maintaining package structure
COPY services/__init__.py ${LAMBDA_TASK_ROOT}/services/
COPY services/backend_orchestrator/ ${LAMBDA_TASK_ROOT}/services/backend_orchestrator/

# Lambda entrypoint at task root
COPY services/backend_orchestrator/lambda_function.py ${LAMBDA_TASK_ROOT}/

ENV PYTHONPATH="${LAMBDA_TASK_ROOT}:${LAMBDA_TASK_ROOT}/libs"

CMD ["lambda_function.handler"]
```

### `backend/services/db_management/Dockerfile`

```dockerfile
FROM --platform=linux/amd64 public.ecr.aws/lambda/python:3.11

# Install dependencies (paths relative to DockerContext: backend/)
COPY services/db_management/requirements.in ./
RUN pip install --no-cache-dir -r requirements.in

# Copy shared libs (importable as top-level packages via PYTHONPATH)
COPY libs/ ${LAMBDA_TASK_ROOT}/libs/

# Copy service code maintaining package structure
COPY services/__init__.py ${LAMBDA_TASK_ROOT}/services/
COPY services/db_management/ ${LAMBDA_TASK_ROOT}/services/db_management/

# Lambda entrypoint at task root
COPY services/db_management/lambda_function.py ${LAMBDA_TASK_ROOT}/

ENV PYTHONPATH="${LAMBDA_TASK_ROOT}:${LAMBDA_TASK_ROOT}/libs"

CMD ["lambda_function.handler"]
```

### `backend/services/db_management/alembic.ini`

```ini
# A generic, single database configuration.

[alembic]
script_location = services/db_management/alembic
prepend_sys_path = .
version_path_separator = os

sqlalchemy.url = postgresql+psycopg2://DB_USER:DB_Password@DB_Host:DB_PORT/DB_Name

[post_write_hooks]

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

---

---

## `template.yaml` (repo root)

AWS SAM template. Deploys `backend_orchestrator` and `db_management` as Lambda functions behind one shared HTTP API. Add more `AWS::Serverless::Function` blocks here as new services get scaffolded under `backend/services/`.

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Transform: AWS::Serverless-2016-10-31

Description: >
  $ARGUMENTS — Serverless backend (Lambda + API Gateway)

# ─────────────────────────────────────────────────────────────────────────────
# Parameters
# ─────────────────────────────────────────────────────────────────────────────

Parameters:
  Stack:
    Type: String
  Environment:
    Type: String
  CI:
    Type: String
    Default: "True"
    AllowedValues:
      - "True"
      - "False"
  SecretName:
    Type: String
  LambdaExecutionRole:
    Type: String
  SecurityGroup:
    Type: String
    Description: Security Group ID for the Lambda function.
  SubnetOne:
    Type: String
    Description: First Subnet ID for the Lambda function.
  SubnetTwo:
    Type: String
    Description: Second Subnet ID for the Lambda function.

# ─────────────────────────────────────────────────────────────────────────────
# Globals — applied to all Lambda functions
# ─────────────────────────────────────────────────────────────────────────────
Globals:
  Function:
    Architectures: [x86_64]
    Timeout: 120
    MemorySize: 512
    Tracing: Active
    Environment:
      Variables:
        JWT_ALGORITHM: HS256
        JWT_EXPIRES_MINUTES: '1440'
        LOG_LEVEL: INFO
        ENVIRONMENT: !Ref Environment
        SEC_NAME: !Ref SecretName
    VpcConfig:
      SubnetIds:
        - !Ref SubnetOne
        - !Ref SubnetTwo
      SecurityGroupIds:
        - !Ref SecurityGroup

# ─────────────────────────────────────────────────────────────────────────────
# Resources
# ─────────────────────────────────────────────────────────────────────────────
Resources:

  # ── Shared API Gateway HTTP API ──────────────────────────────────────────
  HttpApi:
    Type: AWS::Serverless::HttpApi
    Properties:
      StageName: !Ref Environment
      CorsConfiguration:
        AllowOrigins:
          - '*'
        AllowHeaders:
          - Content-Type
          - Authorization
        AllowMethods:
          - GET
          - POST
          - PUT
          - PATCH
          - DELETE
          - OPTIONS
      DefaultRouteSettings:
        ThrottlingBurstLimit: 200
        ThrottlingRateLimit: 100
      Tags:
        Project: $ARGUMENTS
        Environment: !Ref Environment

  # ── Lambda: Backend Orchestrator ─────────────────────────────────────────
  BackendOrchestratorFunction:
    Type: AWS::Serverless::Function
    Metadata:
      DockerContext: backend
      Dockerfile: services/backend_orchestrator/Dockerfile
      DockerTag: backend-orchestrator-v1
    Properties:
      FunctionName: !Sub ${Stack}-${Environment}-backend-orchestrator
      Description: Main API — mounts every route module under /api
      PackageType: Image
      ImageConfig:
        Command: ["lambda_function.handler"]
      Role: !Ref LambdaExecutionRole
      LoggingConfig:
        LogGroup: !Ref BackendOrchestratorLogGroup
      Events:
        ApiProxyGet:
          Type: HttpApi
          Properties:
            ApiId: !Ref HttpApi
            Path: /api/{proxy+}
            Method: GET
        ApiProxyPost:
          Type: HttpApi
          Properties:
            ApiId: !Ref HttpApi
            Path: /api/{proxy+}
            Method: POST
        ApiProxyPut:
          Type: HttpApi
          Properties:
            ApiId: !Ref HttpApi
            Path: /api/{proxy+}
            Method: PUT
        ApiProxyPatch:
          Type: HttpApi
          Properties:
            ApiId: !Ref HttpApi
            Path: /api/{proxy+}
            Method: PATCH
        ApiProxyDelete:
          Type: HttpApi
          Properties:
            ApiId: !Ref HttpApi
            Path: /api/{proxy+}
            Method: DELETE
        ApiRootGet:
          Type: HttpApi
          Properties:
            ApiId: !Ref HttpApi
            Path: /api
            Method: GET
        ApiRootPost:
          Type: HttpApi
          Properties:
            ApiId: !Ref HttpApi
            Path: /api
            Method: POST
        HealthCheck:
          Type: HttpApi
          Properties:
            ApiId: !Ref HttpApi
            Path: /health
            Method: GET
      Tags:
        Project: $ARGUMENTS
        Service: backend-orchestrator
        Environment: !Ref Environment

  BackendOrchestratorLogGroup:
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: !Sub /aws/lambda/${Stack}-${Environment}-backend-orchestrator
      RetentionInDays: 14

  # ── Lambda: DB Management ─────────────────────────────────────────────────
  DbManagementFunction:
    Type: AWS::Serverless::Function
    Metadata:
      DockerContext: backend
      Dockerfile: services/db_management/Dockerfile
      DockerTag: db-management-v1
    Properties:
      FunctionName: !Sub ${Stack}-${Environment}-db-management
      Description: Database health check and migration runner
      PackageType: Image
      ImageConfig:
        Command: ["lambda_function.handler"]
      Role: !Ref LambdaExecutionRole
      LoggingConfig:
        LogGroup: !Ref DbManagementLogGroup
      Timeout: 120
      Events:
        DbProxyGet:
          Type: HttpApi
          Properties:
            ApiId: !Ref HttpApi
            Path: /db/{proxy+}
            Method: GET
        DbProxyPost:
          Type: HttpApi
          Properties:
            ApiId: !Ref HttpApi
            Path: /db/{proxy+}
            Method: POST
        DbRootGet:
          Type: HttpApi
          Properties:
            ApiId: !Ref HttpApi
            Path: /db
            Method: GET
        DbRootPost:
          Type: HttpApi
          Properties:
            ApiId: !Ref HttpApi
            Path: /db
            Method: POST
      Tags:
        Project: $ARGUMENTS
        Service: db-management
        Environment: !Ref Environment

  DbManagementLogGroup:
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: !Sub /aws/lambda/${Stack}-${Environment}-db-management
      RetentionInDays: 14

# ─────────────────────────────────────────────────────────────────────────────
# Outputs
# ─────────────────────────────────────────────────────────────────────────────
Outputs:
  ApiBaseUrl:
    Description: API Gateway HTTP API base URL
    Value: !Sub https://${HttpApi}.execute-api.${AWS::Region}.amazonaws.com/${Environment}
    Export:
      Name: !Sub api-url-${Environment}

  BackendOrchestratorArn:
    Description: ARN of the backend orchestrator Lambda
    Value: !GetAtt BackendOrchestratorFunction.Arn

  DbManagementArn:
    Description: ARN of the DB management Lambda
    Value: !GetAtt DbManagementFunction.Arn
```

> When a new service gets scaffolded under `backend/services/<name>/` with its own `Dockerfile` and `lambda_function.py`, add a matching `AWS::Serverless::Function` + `AWS::Logs::LogGroup` block above, following the same pattern (`DockerContext: backend`, route events under a unique path prefix, `FunctionName: !Sub ${Stack}-${Environment}-<name>`).

---

After creating all files, confirm the structure was created successfully by listing the `backend/` directory tree.
