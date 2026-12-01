# Security audit checklist (auditor, AUDIT: security)

> Ported from the former v1 security audit skill (git tag `v2-before-v1-removal` has the original): the checklist, verdicts, auto-escalation triggers and rules are verbatim. The interactive parts
> (asking the user what to review), the v1 output format and the v1 PR gate were dropped. The auditor returns JSON (see `agents/auditor.md`).

## How the auditor uses this
- Judge each item from the diff and the code around it. A failed item is a finding with file:line, quoted evidence and a fix.
- Items that cannot be judged from the code are not passes: mention them in `report_markdown` as needs clarification.
- Severity (see `severity-and-verdicts.md`): secrets in code, or a dependency with a known CVE that affects this app = **P0** (BLOCKED).
  Any other failed item that exposes data or bypasses auth = **P1**. Hygiene gaps = P2 or P3.
- If an auto-escalation trigger below fires: verdict `NEEDS REVIEW`, plus one P1 finding that names the trigger.
- Write the report to `docs/<KEY>/security-report.md` (via `report_markdown`) and the audits summary entry `security`.

## Additional v2 checks (from the earlier short checklist)
Unsafe deserialisation; file upload and path traversal; logging of sensitive values; error messages that leak internals; RLS enabled on every new
Supabase table; new dependencies added to the project.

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

## Verdicts

**CLEAR — no security issues found** — all applicable items pass

**BLOCKED — resolve failures before deploying** — failures found. List each. Do not deploy until cleared.

**NEEDS REVIEW — escalate to security team** — issues beyond the scope of this checklist, or findings that require a security specialist.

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

## Rules

- Secrets in code = immediate BLOCKED, no exceptions
- If a package has a known CVE that affects this app's usage: BLOCKED
- Security check does not replace a penetration test — it is a pre-deploy gate
- For EHR/FHIR integrations: always validate launch context and token claims
- Run after every significant code change, not just once at project start
