# HIPAA audit checklist (only when facts.has_phi)

PHI inventory (fields, where stored/logged); encryption in transit and at rest; access control and audit trail
for reads/writes of PHI; minimum necessary; no PHI in logs, URLs, analytics or error trackers; retention/delete
path; third-party processors have a BAA. Write to `docs/<KEY>/hipaa-report.md` (never `security-report.md`).
Verdict BLOCKED on any exposed PHI.
