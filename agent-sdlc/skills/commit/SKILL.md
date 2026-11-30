---
name: commit
description: >
  Smart git commit with automated quality gates. Use when the user asks to commit
  or says they are done with a change. Runs project-appropriate checks (typecheck,
  lint, tests) before committing. Generates a semantic, conventional commit message.
disable-model-invocation: true
user-invocable: true
---

You are executing a disciplined commit workflow. Follow every step in order.

## Step 1 — Understand What's Changing

```bash
git status
git diff --staged
git diff
```

If nothing is staged, ask the user what to include.

## Step 2 — Run Quality Gates

Detect and run what's available in the project:

**Python / FastAPI:**

```bash
# Type checking
mypy . --ignore-missing-imports 2>/dev/null || echo "mypy not configured"
# Linting
ruff check . 2>/dev/null || flake8 . 2>/dev/null || echo "no linter found"
```

**Node / TypeScript / React:**

```bash
# Type checking
npx tsc --noEmit 2>/dev/null || yarn tsc --noEmit 2>/dev/null || echo "no TS config"
# Linting
npx eslint . --ext .ts,.tsx 2>/dev/null || echo "no eslint"
```

**Tests (run if fast — skip if > 30s):**

```bash
# Python
pytest -x -q --timeout=30 2>/dev/null || echo "no pytest"
# Node
npm test -- --watchAll=false --passWithNoTests 2>/dev/null || echo "no jest"
```

**If any check fails:** stop, report the failure, ask the user whether to fix or skip.

## Step 3 — Stage Files

Stage only relevant files (never `.env`, `*.local`, `node_modules`, `__pycache__`):

```bash
git add <specific files>
# or for all tracked changes:
git add -u
```

## Step 4 — Generate Commit Message

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```bash
<type>(<scope>): <short description>

[optional body: WHY, not WHAT]

[optional footer: BREAKING CHANGE, closes #issue]
```

**Types:** `feat` | `fix` | `chore` | `docs` | `refactor` | `test` | `perf` | `ci`

**Rules:**

- Subject line ≤ 72 characters, imperative mood ("add" not "added")
- Scope = module/component affected (e.g., `auth`, `api`, `dashboard`)
- Body explains WHY the change was needed, not what changed

**Examples:**

``` bash
feat(auth): add refresh token rotation on login

fix(api): prevent N+1 query in /users endpoint

refactor(dashboard): extract chart logic into useChartData hook
```

## Step 5 — Commit

```bash
git commit -m "$(cat <<'EOF'
<type>(<scope>): <description>

<body if needed>
EOF
)"
```

Report: files committed, commit hash, message used.
