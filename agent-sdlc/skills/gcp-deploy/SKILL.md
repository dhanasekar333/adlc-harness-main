---
name: gcp-deploy
description: Deploy services to GCP Cloud Run. Use when asked to deploy to Cloud Run, GCP, or ship a backend service. Triggers on "deploy to Cloud Run", "deploy to GCP", "ship to GCP".
disable-model-invocation: true
---

# /deploy — GCP Cloud Run Deployment

Deploy one or more services to GCP Cloud Run. **Stack-agnostic** — a "service" is anything with a Dockerfile that listens on `$PORT` and exposes a `/health` endpoint. Python/FastAPI, Node.js/Express, Next.js, Go, etc. all deploy the same way; only the build context and the pre-deploy test command differ.

## When this runs — user phrasing

| User says… | Action |
|------------|--------|
| "deploy to Cloud Run" / "deploy the backend to GCP" | run this skill against the target service |
| "ship this to GCP" | run the deploy after the pre-deploy test command passes |
| "/deploy" | invoke directly |

---

## Step 0 — Load config from .env

Read all deploy config from `.env` in the project root:

```bash
GCP_PROJECT=$(grep '^GCP_PROJECT=' .env | cut -d '=' -f2-)
GCP_REGION=$(grep '^GCP_REGION=' .env | cut -d '=' -f2-)
ARTIFACT_REPO=$(grep '^ARTIFACT_REPO=' .env | cut -d '=' -f2-)
BACKEND_SERVICE=$(grep '^BACKEND_SERVICE=' .env | cut -d '=' -f2-)
FRONTEND_SERVICE=$(grep '^FRONTEND_SERVICE=' .env | cut -d '=' -f2-)
BACKEND_URL=$(grep '^BACKEND_URL=' .env | cut -d '=' -f2-)
FRONTEND_URL=$(grep '^FRONTEND_URL=' .env | cut -d '=' -f2-)
JWT_SECRET=$(grep '^JWT_SECRET=' .env | cut -d '=' -f2-)
```

If `.env` doesn't exist, copy `.env.example` to `.env` (or run `/project-context`) and tell the user to fill it in. Verify the values for the service(s) being deployed are non-empty before proceeding. `JWT_SECRET` is only required if the app actually uses it.

---

## Step 1 — Identify the services and their build contexts

Ask the user: "Deploy backend, frontend, or both?" (Rename freely — these are just the two `.env` slots; a project may have only one service.)

For each service to deploy, locate its Dockerfile. **Do not assume a layout.** Detect it:

```bash
# Find candidate Dockerfiles
find . -maxdepth 3 -name 'Dockerfile' -not -path '*/node_modules/*' 2>/dev/null
```

- If exactly one Dockerfile maps to the service, use it.
- If the project keeps services in subdirs (`backend/`, `frontend/`, `api/`, `web/`, etc.), use the matching one.
- If a service has **no** Dockerfile, stop and tell the user to scaffold one first (`/engineering` Step 1b generates a stack-appropriate Dockerfile + `/health` route). Do not invent one silently.

Note for each service: the **image tag** (`${ARTIFACT_REPO}/${SERVICE}:latest`), the **Dockerfile path**, and the **build context** (usually the dir containing the Dockerfile, or the repo root if the build needs sibling files).

---

## Step 2 — Pre-deploy tests (stack-detected)

Run the project's tests before building. Detect the test command rather than assuming one:

- `package.json` with a `test` script present → `npm test` (or `bun test` if it's a bun project)
- `pytest.ini` / `pyproject.toml` / a `tests/` dir with Python → `python -m pytest`
- `go.mod` present → `go test ./...`
- Otherwise → ask the user for the test command, or confirm there are no tests yet

If tests exist and fail, stop — do not deploy. If there are genuinely no tests, warn the user and ask for explicit confirmation to deploy untested code.

---

## Step 3 — Build, push, deploy each service

For each service, run these three in order. Substitute the Dockerfile path and build context detected in Step 1.

### Build (always `--platform linux/amd64` — Cloud Run requires amd64)

```bash
docker build --platform linux/amd64 \
  -t ${ARTIFACT_REPO}/${SERVICE}:latest \
  -f <DOCKERFILE_PATH> <BUILD_CONTEXT>
```

If a frontend needs the backend URL baked in at build time, pass it as a build arg the Dockerfile declares, e.g. `--build-arg API_URL=${BACKEND_URL}` (the arg name is whatever the Dockerfile uses — don't assume `NEXT_PUBLIC_API_URL` unless it's a Next.js app).

### Push

```bash
docker push ${ARTIFACT_REPO}/${SERVICE}:latest
```

### Deploy

```bash
gcloud run deploy ${SERVICE} \
  --image ${ARTIFACT_REPO}/${SERVICE}:latest \
  --region ${GCP_REGION} \
  --project ${GCP_PROJECT} \
  --allow-unauthenticated \
  --set-env-vars "<RUNTIME_ENV_VARS>"
```

Pass only the runtime env vars the service needs (e.g. `JWT_SECRET=...,FRONTEND_URL=...,SECURE_COOKIES=true` for a backend that uses them). Don't set vars the app doesn't read. Cloud Run injects `$PORT` automatically — the service must listen on it.

---

## Step 4 — Verify

```bash
curl ${BACKEND_URL}/health   # or the deployed service's URL
```

Should return `{"status":"ok"}` (or whatever the service's `/health` returns — confirm it's a 200). Report the live URL(s) for every service deployed.

---

## Rules

- Always run Step 0 first — never hardcode any config or secrets.
- Always build with `--platform linux/amd64` — Cloud Run requires amd64.
- Detect the build context and test command per stack — do not assume Python or a `backend/`+`frontend/` layout.
- Run the project's tests (if any) before deploying. No green tests = no deploy unless the user explicitly confirms there are none.
- Every service must listen on `$PORT` and expose `/health`. If it doesn't, fix that before deploying (see `/engineering` Step 1b).
- If a shared secret like `JWT_SECRET` is used, it must match across services.
