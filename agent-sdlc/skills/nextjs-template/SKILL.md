---
name: nextjs-template
description: Standards and generation scripts for Next.js 16 (App Router) frontend projects — read before writing any frontend code. Rules live in references/frontend-structure.md. Triggers on "scaffold the frontend", "set up the Next.js app", "create a new component", "build the frontend for this ticket".
---

# nextjs-template

Standards and generation scripts for Next.js 16 (App Router) frontend projects.

---

## Structure

| Path | Purpose |
| ---- | ------- |
| `${CLAUDE_PLUGIN_ROOT}/references/frontend-structure.md` | Frontend coding standards, architectural conventions, component patterns, naming rules — read before writing any frontend code |
| `scripts/SKILL.md` | Code generation scripts index |
| `scripts/generate-base-code.md` | Scaffold full `frontend/` project from scratch |
| `scripts/generate-component.md` | Generate a new React component |

Coding conventions (component placement, layouts, routes, naming, patterns) live in `${CLAUDE_PLUGIN_ROOT}/references/frontend-structure.md`; read it before writing any frontend code.

The placement matrix, 4 extraction layers, HOC stack, route groups, middleware-only auth guard and route constants are in that same reference.

---

## When to use what

**Starting a new frontend project** → read `${CLAUDE_PLUGIN_ROOT}/references/frontend-structure.md`, then run `scripts/generate-base-code.md`

**Adding a new component** → read `${CLAUDE_PLUGIN_ROOT}/references/frontend-structure.md`, then run `scripts/generate-component.md`

**Implementing code for a ticket** → read `${CLAUDE_PLUGIN_ROOT}/references/frontend-structure.md` for conventions, then write code following those patterns

## When this runs — user phrasing

| User says… | Action |
|------------|--------|
| "scaffold the frontend" / "set up the Next.js app" | read `${CLAUDE_PLUGIN_ROOT}/references/frontend-structure.md`, then run `scripts/generate-base-code.md` |
| "create a new component" / "add a `<Foo>` component" | read `${CLAUDE_PLUGIN_ROOT}/references/frontend-structure.md`, then run `scripts/generate-component.md` |
| "build the frontend for this ticket" | read `${CLAUDE_PLUGIN_ROOT}/references/frontend-structure.md`, then follow its conventions |
