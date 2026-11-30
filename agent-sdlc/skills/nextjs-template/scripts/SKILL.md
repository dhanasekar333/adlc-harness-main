# nextjs-template / scripts

Code generation scripts for Next.js 16 (App Router) frontend projects.

Read this directory's `../reference/SKILL.md` first — it defines the project layout and conventions the generated code must follow.

---

## Available scripts

| Script | When to use |
| ------ | ----------- |
| `generate-base-code.md` | First time setting up a new frontend — scaffolds the full `frontend/` directory tree with Next.js 16 App Router structure |
| `generate-component.md` | Adding a new React component — generates component, types, styles, and test following Bitcot standards |

---

## Usage

### Scaffold full project

Read `generate-base-code.md` completely and follow its instructions.
Pass the project name as `$ARGUMENTS`.

### Generate a new component

Read `generate-component.md` completely and follow its instructions.
Pass a plain-English description of the component as `$ARGUMENTS` (e.g. `"auth queue table with filters"`).
