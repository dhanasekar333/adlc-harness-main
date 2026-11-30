---
name: nextjs-template
description: Standards and generation scripts for Next.js 16 (App Router) frontend projects — read before writing any frontend code. Load alongside component-architecture and layout-architecture. Triggers on "scaffold the frontend", "set up the Next.js app", "create a new component", "build the frontend for this ticket".
---

# nextjs-template

Standards and generation scripts for Next.js 16 (App Router) frontend projects.

---

## Structure

| Path | Purpose |
| ---- | ------- |
| `reference/SKILL.md` | Frontend coding standards, architectural conventions, component patterns, naming rules — read before writing any frontend code |
| `scripts/SKILL.md` | Code generation scripts index |
| `scripts/generate-base-code.md` | Scaffold full `frontend/` project from scratch |
| `scripts/generate-component.md` | Generate a new React component |

Coding conventions (frontend standards, architectural conventions, component patterns, naming rules) live inline in this file's "Conventions" sections below — read before writing any frontend code.

**Required companion skills** (load alongside this file on every frontend write):

- `skills/component-architecture/SKILL.md` — placement matrix + 4 extraction layers for new components and pages
- `skills/layout-architecture/SKILL.md` — HOC stack, route groups, middleware-only auth guard, route constants for new pages/layouts

---

## When to use what

**Starting a new frontend project** → read `reference/SKILL.md`, then run `scripts/generate-base-code.md`

**Adding a new component** → read `reference/SKILL.md`, then run `scripts/generate-component.md`

**Implementing code for a ticket** → read `reference/SKILL.md` for conventions, then write code following those patterns

## When this runs — user phrasing

| User says… | Action |
|------------|--------|
| "scaffold the frontend" / "set up the Next.js app" | read `reference/SKILL.md`, then run `scripts/generate-base-code.md` |
| "create a new component" / "add a `<Foo>` component" | read `reference/SKILL.md`, then run `scripts/generate-component.md` |
| "build the frontend for this ticket" | read `reference/SKILL.md`, then follow its conventions |
