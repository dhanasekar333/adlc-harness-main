# Security audit checklist (read-only auditor)

Secrets in code/config; injection (SQL, command, template); authN/authZ on every new route; input validation
at boundaries; unsafe deserialisation; CORS/CSRF; dependency additions; file upload/path traversal; logging of
sensitive values; error messages leaking internals; RLS on every new Supabase table. Each finding: severity,
file:line, quoted evidence, fix. Report to `docs/<KEY>/security-report.md` and the audits summary entry `security`.
