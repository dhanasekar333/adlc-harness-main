# docs/<KEY>/state.json

```json
{
  "schema": 1, "key": "ICSCP-8", "mode": "jira|chat", "branch": "feature/ICSCP-8-faq", "base_branch": "main",
  "context": {"TICKET_KEY":"", "STORY_TITLE":"", "STORY_PERSONA":"",
              "ACCEPTANCE_CRITERIA":[{"id":"AC-001","text":"","requirement":""}],
              "TEST_CASES":[{"id":"TC-001","text":""}], "REMOTE_LINKS":[]},
  "facts": {"has_ui":true, "has_schema":false, "has_phi":false, "has_figma":false,
            "tiers_not_applicable":[{"tier":"api","reason":"no endpoints"}]},
  "stages": {"plan": {"status":"done","at":"..."}},
  "flags":  {"CHECKS_PASSED": {"status":"pass","reason":"","at":"..."}},
  "waivers": [{"flag":"E2E_PASSED","reason":"user approved","at":"..."}],
  "deviations": [], "decisions": []
}
```
Rules: only `scripts/state.py` writes this file (enforced by `hooks/guard_state.py`, which blocks Write, Edit and shell writes to it). Subagents receive the path, never copies of values.
Facts are recorded by the planner after the plan is approved; conditional stages skip only when a fact is explicitly False.
