# Posting to Jira safely

- Comments use ADF. Build with `scripts/adf.py`; lint with `scripts/jira_lint.py` before posting.
- Links must be real `link` marks (`[text](url)`), never bare URLs.
- Never write `AC-001`/`TC-001` in Jira text: Jira auto-links key-like tokens. Use `adf.py --humanize` ("Criterion 1").
- Post only after the artifact exists on disk and the gate passed. One comment per milestone (PR opened, docs published).
