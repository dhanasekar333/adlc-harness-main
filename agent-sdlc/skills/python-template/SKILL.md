---
name: python-template
description: Standards and generation scripts for Python / FastAPI backend projects deployed on AWS Lambda — read before writing any backend code. Triggers on "scaffold the backend", "set up the FastAPI project", "add a new endpoint", "create a feature route", "build the backend for this ticket".
---

# python-template

Standards and generation scripts for Python / FastAPI backend projects deployed on AWS Lambda.

---

## Structure

| Path | Purpose |
| ---- | ------- |
| `${CLAUDE_PLUGIN_ROOT}/references/backend-structure.md` | Project layout, coding conventions, libs/ structure, import patterns — read before writing any backend code |
| `scripts/SKILL.md` | Code generation scripts index |
| `scripts/generate-base-code.md` | Scaffold full `backend/` project from scratch |
| `scripts/generate-endpoint.md` | Generate a new feature route module |

Coding conventions (project layout, libs/ and services/ structure, route modules, import patterns) live in `${CLAUDE_PLUGIN_ROOT}/references/backend-structure.md`; read it before writing any backend code.

---

## When to use what

**Starting a new backend project** → read `${CLAUDE_PLUGIN_ROOT}/references/backend-structure.md`, then run `scripts/generate-base-code.md`

**Adding a new feature/endpoint** → read `${CLAUDE_PLUGIN_ROOT}/references/backend-structure.md`, then run `scripts/generate-endpoint.md`

**Implementing code for a ticket** → read `${CLAUDE_PLUGIN_ROOT}/references/backend-structure.md` for conventions, then write code following those patterns

## When this runs — user phrasing

| User says… | Action |
|------------|--------|
| "scaffold the backend" / "set up the FastAPI project" | read `${CLAUDE_PLUGIN_ROOT}/references/backend-structure.md`, then run `scripts/generate-base-code.md` |
| "add a new endpoint" / "create a feature route" | read `${CLAUDE_PLUGIN_ROOT}/references/backend-structure.md`, then run `scripts/generate-endpoint.md` |
| "build the backend for this ticket" | read `${CLAUDE_PLUGIN_ROOT}/references/backend-structure.md`, then follow its conventions |
