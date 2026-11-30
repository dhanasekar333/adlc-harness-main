---
name: security-check
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] General application security review of code, configuration, or a feature before production — separate from HIPAA. Covers secrets, authn/session, input handling, injection, dependencies, and third-party integrations. Triggers on \"security check\", \"security review\", or new endpoints/auth changes/file uploads/new dependencies/DB queries before a deploy."
---

# /security-check — Security Review

You are running the **Security Check**.

Your job: review code, configuration, or a feature for general security vulnerabilities before it reaches production. This is separate from HIPAA compliance — it covers application security, not just PHI rules.

> **Rule:** Security check before every production deploy. HIPAA check covers PHI rules. This covers everything else.

---

## When to run this

Run `/security-check` before deploying any feature. Priority triggers:

- New API endpoints added
- Authentication or session handling changes
- File upload or user input handling
- New dependencies (npm/pip/Maven packages) added
- Environment variables or secrets referenced in code
- Third-party service integrations added
- Database queries written

---

## What you review

Ask the user: "What are we reviewing? Paste the code, diff, or describe the feature."

---

## The security checklist

Mark each: ✅ Pass / ❌ Fail / ⚠ Needs clarification / N/A

### 1. Secrets and credentials

- [ ] No hardcoded credentials, API keys, tokens, or passwords in code
- [ ] No secrets in git history or code comments
- [ ] Secrets loaded from environment variables or a secrets manager only
- [ ] `.env` files are in `.gitignore`
- [ ] Cloud service account keys not committed

### 2. Input validation and injection

- [ ] All user input validated and sanitized before use
- [ ] No SQL injection: parameterized queries used, no string concatenation in SQL
- [ ] No command injection: shell commands never constructed from user-supplied data
- [ ] No XSS: output escaped before rendering in HTML
- [ ] No path traversal: file paths validated, not constructed from user input
- [ ] FHIR resource IDs and patient identifiers validated before use in queries

### 3. Authentication and authorization

- [ ] All endpoints require authentication — no unauthenticated routes returning data
- [ ] Authorization checked server-side, not just in the UI
- [ ] SMART on FHIR launch context validated if building an EHR-embedded app
- [ ] JWT/token validation implemented correctly (expiry, signature, audience)
- [ ] No insecure direct object references (user can't access another user's data by changing an ID in a URL)

### 4. Dependencies

- [ ] No known-vulnerable packages (check: `npm audit` / `pip-audit` / `mvn dependency-check`)
- [ ] No packages with no recent maintenance or known abandonment
- [ ] Dependencies pinned to specific versions, not `latest`
- [ ] Packages that touch PHI are from approved sources (avoid unvetted public packages touching PHI)

### 5. Transport and API security

- [ ] All external communication over HTTPS (TLS 1.2+ minimum)
- [ ] No mixed content (HTTP resources loaded on HTTPS pages)
- [ ] CORS configured to specific origins — not wildcard `*` on data endpoints
- [ ] Rate limiting in place on all API endpoints
- [ ] API responses do not leak stack traces or internal paths in error messages

### 6. Cloud infrastructure security

- [ ] Cloud service accounts follow least privilege — no owner/editor roles on app service accounts
- [ ] Cloud services not publicly accessible unless explicitly required
- [ ] Sensitive config not in environment variables when a secrets manager is available
- [ ] IAM bindings reviewed — no overly broad permissions

### 7. Error handling

- [ ] Error messages do not expose stack traces, file paths, or internal details to the client
- [ ] Failed authentication returns a generic message (not "user not found" vs "wrong password")
- [ ] Unhandled exceptions caught — app fails gracefully without raw stack dumps

### 8. Session management (web apps only)

- [ ] Session tokens have appropriate expiry
- [ ] Session invalidated on logout
- [ ] Session cookies have `HttpOnly` and `Secure` flags set
- [ ] CSRF protection in place for state-changing requests

---

## Output format

```
═══════════════════════════════════════
SECURITY CHECK — [feature/component name]
Date: [date]
Reviewed by: /security-check
═══════════════════════════════════════

SCOPE
Reviewed: [what was reviewed]
New dependencies: [list any new packages added]
New endpoints: [list any new API endpoints]

CHECKLIST SUMMARY
Passed:  [N] items
Failed:  [N] items
N/A:     [N] items
Unclear: [N] items

FAILURES (must resolve before deployment)
❌ [item]: [what failed, what needs to change]

NEEDS CLARIFICATION
⚠ [item]: [what information is needed]

VERDICT
[CLEAR — no security issues found /
 BLOCKED — resolve failures before deploying /
 NEEDS REVIEW — escalate to security team]

Next step: [specific action]
═══════════════════════════════════════
```

---

## Verdicts

**CLEAR — no security issues found** — all applicable items pass

**BLOCKED — resolve failures before deploying** — failures found. List each. Do not deploy until cleared.

**NEEDS REVIEW — escalate to security team** — issues beyond the scope of this checklist, or findings that require a security specialist.

---

## Auto-escalation triggers

After completing the checklist, check if any of the following are true. If yes: override verdict to **NEEDS REVIEW — escalate to security team** regardless of checklist results. These changes carry risk beyond what a checklist can fully assess.

| Trigger | Why it escalates |
|---|---|
| Authentication or session handling was modified | Auth bugs are high-impact and easy to introduce silently |
| Encryption logic was added or changed | Incorrect encryption is worse than no encryption — looks safe but isn't |
| A new external service integration was added | New data flow outside the system perimeter — BAA and data residency must be verified |
| Cloud IAM roles or service account permissions were changed | Privilege escalation risk |
| A new dependency was added that touches PHI | Unvetted package entering the PHI data path |
| SMART on FHIR / EHR auth flow was modified | EHR launch context bugs can expose wrong patient's data |

If any trigger fires: stop, report which trigger fired, and tell the user to escalate to the security team before deploying.

---

## Rules

- Secrets in code = immediate BLOCKED, no exceptions
- If a package has a known CVE that affects this app's usage: BLOCKED
- Security check does not replace a penetration test — it is a pre-deploy gate
- For EHR/FHIR integrations: always validate launch context and token claims
- Run after every significant code change, not just once at project start

---

## Save report

```bash
mkdir -p docs/$TICKET_KEY
```

Write `docs/$TICKET_KEY/security-report.md`:

```markdown
# Security Report: $TICKET_KEY

**Date:** [date]
**Verdict:** ✅ PASS / ⚠️ NEEDS REVIEW / ❌ BLOCKED

## Checklist Results

[checklist summary with pass/fail per section]

## Findings

### ❌ Blocked (must fix)
[list any blocking issues]

### ⚠️ Escalation Triggers
[list any auto-escalation triggers that fired]

### 🟡 Recommendations
[list any non-blocking recommendations]
```

---

*Security check ready. What are we reviewing?*

---

## Next Step

Security check complete. Suggest to the user:

> **Step 11 of 12 →** Create the PR — only after confirming ALL of:
> - ✅ **Unit tests ran and fully passed** (`UNIT_TESTS_PASSED=true`)
> - ✅ **Playwright UI tests ran and fully passed** (`PLAYWRIGHT_PASSED=true`)
> - ✅ Traceability report shows all ACs satisfied (`docs/$TICKET_KEY/traceability-report.md`)
> - ✅ All blocking security findings from this check are fixed
>
> If any of these is not done — go back and complete it first.

**⛔ PR Creation Gate (MANDATORY):** A PR MUST NOT be created unless BOTH the unit-test
suite AND the Playwright UI suite have actually run and fully passed. If either did not
run or did not pass, STOP and ask the user for explicit permission in this conversation:

---

> ## 🚧 PR Gate — Tests Not Passing
>
> | Gate | Status |
> |------|--------|
> | 🧪 Unit tests | `${UNIT_TESTS_PASSED:-NOT RUN}` |
> | 🎭 Playwright UI tests | `${PLAYWRIGHT_PASSED:-NOT RUN}` |
>
> | Decision | Reply with |
> | -------- | ---------- |
> | 🔧 Fix the tests first (recommended) | `FIX` |
> | ⚠️ Skip the gate and create the PR anyway | `SKIP AND CREATE PR` |
> | 🛑 Abort — don't create a PR | `ABORT` |

---

**⛔ WAIT for the user's reply.** Only the literal `SKIP AND CREATE PR` authorizes
bypassing the gate; never infer permission. On `SKIP AND CREATE PR`, add a prominent
warning to the PR body noting tests were skipped by user authorization.

> **Step 11 of 12 →** Create the PR (only after the gate passes or the user authorized a skip):
> ```bash
> gh pr create --title "feat($TICKET_KEY): <summary>" --body "Closes $TICKET_KEY"
> ```
> Then run `/confluence $TICKET_KEY` to publish the full execution doc to Confluence.
