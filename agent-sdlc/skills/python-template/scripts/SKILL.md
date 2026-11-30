# python-template / scripts

Code generation scripts for Python / FastAPI backend projects.

Read this directory's `../reference/SKILL.md` first — it defines the project layout and conventions the generated code must follow.

---

## Available scripts

| Script | When to use |
| ------ | ----------- |
| `generate-base-code.md` | First time setting up a new backend — scaffolds the full `backend/` directory tree with libs, services, Alembic, Dockerfiles |
| `generate-endpoint.md` | Adding a new feature — generates a complete route module (router, schemas, models, repository, service) inside `backend_orchestrator` |

---

## Usage

### Scaffold full project

Read `generate-base-code.md` completely and follow its instructions.
Pass the project name as `$ARGUMENTS`.

### Generate a new endpoint

Read `generate-endpoint.md` completely and follow its instructions.
Pass a plain-English description of the feature as `$ARGUMENTS` (e.g. `"user profile management"`).
