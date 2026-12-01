# HIPAA audit checklist (auditor, AUDIT: hipaa; only when facts.has_phi)

> Ported from the former v1 HIPAA audit skill (git tag `v2-before-v1-removal` has the original): the PHI list, checklist, verdicts and rules are verbatim, with two documented edits (the active scan reads the
> `DIFF` input instead of asking the user to paste a diff; the "ask the user" line was dropped). The v1 output format was dropped. The auditor returns JSON.

## How the auditor uses this
- Judge each item from the diff and the code around it. A failed item is a finding with file:line, quoted evidence and a fix.
- Verdict vocabulary is the v2 one: v1 `COMPLIANT` = `CLEAR`; `BLOCKED` and `NEEDS REVIEW` are unchanged.
- Severity: PHI in code, logs, URLs or test fixtures; unresolved encryption or access-control failure; PHI sent to a service without a BAA = **P0**
  (BLOCKED, any exposed PHI). Other failed items = P1. If a finding is unclear (is this PHI?), flag it rather than pass it.
- Write the report to `docs/<KEY>/hipaa-report.md` (via `report_markdown`; never `security-report.md`).

## Additional v2 checks (from the earlier short checklist)
Minimum necessary; no PHI in analytics or error trackers; a retention and delete path exists; third-party processors have a BAA.

---

## What you review

Identify all PHI in scope:

- Patient name, DOB, address, phone, email
- Medical record number (MRN), account number
- Diagnosis, medications, lab results, clinical notes
- Device identifiers, IP addresses tied to patients
- Any combination of data that could identify a patient

## The HIPAA compliance checklist

Mark each: ✅ Pass / ❌ Fail / ⚠ Needs clarification / N/A

### 1. PHI inventory

- [ ] All PHI fields in this feature are identified and documented
- [ ] PHI data flows mapped: where it comes from, where it goes, where it's stored
- [ ] No PHI collected beyond what is minimum necessary for the feature's purpose
- [ ] PHI retention period defined (how long is it kept, when is it deleted)

### 2. Encryption

- [ ] PHI encrypted at rest (AES-256 or equivalent)
- [ ] PHI encrypted in transit (TLS 1.2 minimum, TLS 1.3 preferred)
- [ ] Encryption keys managed through approved key management (KMS or equivalent)
- [ ] Backups containing PHI are also encrypted

### 3. PHI leakage prevention

**Active scan — run this against the diff before judging the boxes:**

Scan the change set (the `DIFF` input) for these PHI patterns:

- Real-sounding names in test fixtures, seed data, or comments (e.g. `John Smith`, `Jane Doe` with accompanying medical data)
- Hardcoded MRN, SSN, DOB, phone, or email values in any non-production code
- Patient identifiers in log statements: `logger.info(...)`, `console.log(...)`, `print(...)` calls that include patient fields
- PHI in assert/test strings: `assertEqual(patient.name, "...")`
- Any string that looks like a real medical record number or diagnosis code used as a literal

Flag every instance found. Each is a ❌ failure — PHI in code is a breach risk regardless of whether it reaches production.

- [ ] PHI does not appear in application logs
- [ ] PHI does not appear in error messages returned to the client
- [ ] PHI does not appear in URLs or query parameters
- [ ] PHI does not appear in browser localStorage or sessionStorage
- [ ] PHI does not appear in analytics or monitoring tools
- [ ] No PHI in git history or code comments
- [ ] No PHI in test fixtures, seed data, or hardcoded test assertions

### 4. Access control

- [ ] Authentication required before any PHI is accessible
- [ ] Role-based access control implemented — users only see PHI for patients in their care
- [ ] Minimum necessary principle enforced at the API/query level
- [ ] Session timeout enforced (15 min idle maximum for clinical applications)
- [ ] MFA required for access to PHI

### 5. Audit logging

- [ ] Every PHI access logged: user ID, timestamp, patient record accessed, action
- [ ] Every PHI modification logged: what changed, before/after, who, when
- [ ] Failed access attempts logged
- [ ] Audit logs are append-only (cannot be modified or deleted by the app)
- [ ] Audit logs retained per organizational policy (minimum 6 years per HIPAA)
- [ ] Audit log access itself is restricted and logged

### 6. Third-party services

- [ ] List of all third-party services that will receive PHI
- [ ] BAA (Business Associate Agreement) in place with each one
- [ ] PHI is not sent to services without a BAA (no exceptions)
- [ ] PHI stays within approved cloud regions (no cross-border data transfer without approval)

### 7. API security

- [ ] All PHI endpoints require authentication
- [ ] Authorization checked at the endpoint level (not just at the UI)
- [ ] No PHI exposed via public/unauthenticated endpoints
- [ ] Rate limiting on PHI endpoints
- [ ] Input validation on all fields that accept PHI

### 8. De-identification (if applicable)

- [ ] If using de-identified data: de-identification follows HIPAA Safe Harbor or Expert Determination method
- [ ] De-identification is verified — re-identification risk assessed
- [ ] De-identified data is labeled and handled separately from PHI

### 9. Incident response

- [ ] Data breach detection in place (logging + alerting on anomalous PHI access)
- [ ] Incident response plan referenced (who to call if PHI is exposed)
- [ ] HIPAA breach notification requirements understood (60-day notification rule)

## Verdicts

**COMPLIANT — cleared for PHI handling** — all applicable items pass

**BLOCKED — resolve failures before handling PHI** — failures found. List each. Do not deploy until cleared.

**NEEDS REVIEW — escalate to privacy/security team** — issues that require a privacy officer or security team to weigh in. Do not proceed without their input.

## Rules

- Never approve PHI handling with unresolved encryption or access control failures
- BAA requirement is absolute — no PHI to any third party without a signed BAA
- PHI in logs is a breach risk — flag every instance, no exceptions
- HIPAA check does not replace a formal security review process — it prepares for it
- If a finding is unclear (e.g., "does this count as PHI?"): err on the side of caution and flag it

---

*HIPAA check ready. What are we reviewing?*
