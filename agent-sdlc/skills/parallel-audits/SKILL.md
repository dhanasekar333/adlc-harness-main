---
name: parallel-audits
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Use when the SDLC post-implementation audit step needs to run all audit passes concurrently. Triggered by the security step of `jira-story-executor` (replaces sequential STEP 7.5), or by requests like \"run security + design + a11y audits in parallel\", \"audit concurrently\", \"speed up audits\", \"all audits at once\". Dispatches one subagent per audit domain — security (OWASP + secrets), design (DESIGN.md conformance + token hygiene), accessibility (WCAG + hipaa when PHI is in scope), and UI/UX upgrade (ui-ux-pro-max style/palette/pattern review on UI files) — in a single Agent batch so they execute concurrently, then aggregates findings into a single P0/P1/P2/P3 report. Generic across projects; each subagent reads its own audit skill so per-domain rules stay unchanged."
---

# Parallel Audits — Concurrent Domain Audits

## Purpose

Run all post-implementation audit passes at once instead of one-after-another. Independent audits run as parallel subagents in a single Agent batch:

| Audit | Subagent reads | Scope |
|---|---|---|
| **Security** | `skills/security-check/SKILL.md` | OWASP Top 10, secrets, IAM, auth flows |
| **Design** | `skills/desgin-audit/SKILL.md` | DESIGN.md conformance, token hygiene, component spec |
| **Accessibility** | WCAG 2.1 AA checklist (read inline) | A11y rules, ARIA, keyboard nav, contrast |
| **HIPAA** (when PHI in scope) | `skills/hipaa-check/SKILL.md` | PHI handling, audit logs, encryption |
| **UI/UX Upgrade** (UI files only) | `ui-ux-pro-max` skill | Style consistency, palette, typography, patterns — upgrade recommendations |
| **UI Polish** (UI files only) | `impeccable` skill | Visual hierarchy, cognitive load, empty/error states, spacing, animation, micro-interactions |
| **Over-engineering** (opt-in, `RUN_PONYTAIL_AUDIT=true`) | `ponytail:ponytail-audit` | Whole-repo scan for dead abstractions, unneeded deps, reinvented stdlib — advisory only |

Wall-clock = slowest single audit, not the sum. A 6 min security + 4 min design + 5 min a11y runs in ~6 min instead of ~15 min.

## When to invoke

- From `jira-story-executor` STEP 7.5 (replaces sequential security-check pass).
- Directly by the user: `/parallel-audits $TICKET_KEY` or "audit ICSCP-10 in parallel".

## Required inputs

- `TICKET_KEY` — e.g. `ICSCP-10`
- `CHANGED_FILES` — from `git diff main...HEAD --name-only`
- `ACCEPTANCE_CRITERIA[]` — from `docs/$TICKET_KEY/tasks.md`
- Optional: `HAS_PHI` (bool) — whether the feature touches protected health information

If `HAS_PHI` is true, include HIPAA audit in the batch. Default: false (skip HIPAA).

- Optional: `RUN_PONYTAIL_AUDIT` (bool) — whole-repo over-engineering scan. Default: false. Not run per-ticket; caller sets true for periodic passes (e.g. pre-release, quarterly), since it's whole-repo scope, not diff scope like the other audits.

---

## Process

### STEP 1 — Decide applicable audits (sync, fast)

```bash
CHANGED=$(git diff main...HEAD --name-only)

# Security audit always applies
echo "APPLY:security"

# Design audit applies if UI files changed
echo "$CHANGED" | grep -qE '\.(tsx|jsx|vue|svelte|css|scss)$' && echo "APPLY:design"

# A11y audit applies if UI files changed
echo "$CHANGED" | grep -qE '\.(tsx|jsx|vue|svelte|css|scss)$' && echo "APPLY:a11y"

# HIPAA applies only if feature touches PHI (caller passes HAS_PHI=true)
[ "${HAS_PHI:-false}" = "true" ] && echo "APPLY:hipaa"

# UI/UX upgrade audit applies if UI files changed
echo "$CHANGED" | grep -qE '\.(tsx|jsx|vue|svelte|css|scss)$' && echo "APPLY:ui-ux-upgrade"

# UI polish audit applies if UI files changed
echo "$CHANGED" | grep -qE '\.(tsx|jsx|vue|svelte|css|scss)$' && echo "APPLY:ui-polish"

# ponytail over-engineering audit only when explicitly requested (whole-repo, not per-ticket)
[ "${RUN_PONYTAIL_AUDIT:-false}" = "true" ] && echo "APPLY:ponytail-audit"
```

Skip audits that don't apply. Never run a domain audit with no inputs.

### STEP 2 — Dispatch subagents in parallel

Issue all applicable Agent tool calls in **one single message** so they execute concurrently. Each agent reads its own audit skill and returns structured findings.

**Agent 1 — Security audit:**
```
Run security audit for $TICKET_KEY.

1. Read agent-sdlc/skills/security-check/SKILL.md completely and follow it.
2. Scope: $CHANGED_FILES (entire diff).
3. Check OWASP Top 10, hardcoded secrets, IAM misconfigurations, broken auth flows.
4. Return P0/P1/P2/P3 findings with file:line citations and remediation.

Return ONLY: {
  "audit":"security",
  "skill":"security-check",
  "p0":[{"file":...,"line":...,"rule":...,"fix":...}],
  "p1":[...], "p2":[...], "p3":[...],
  "summary":"N P0, N P1, ..."
}
```

**Agent 2 — Design audit:**
```
Run design audit for $TICKET_KEY.

1. Read agent-sdlc/skills/desgin-audit/SKILL.md completely and follow it.
2. Scope: $CHANGED_FILES filtered to UI files.
3. If DESIGN.md exists, audit conformance; otherwise run generic token hygiene.
4. Cite companion skills (component-architecture + layout-architecture) on structural violations.
5. Return findings with file:line citations and remediation.

Return ONLY: {
  "audit":"design",
  "skill":"desgin-audit",
  "rules_passed":N,
  "rules_failed":N,
  "findings":[{"file":...,"line":...,"rule":...,"severity":"P0|P1|P2|P3","fix":...}],
  "summary":"N rules violated"
}
```

**Agent 3 — Accessibility audit (WCAG 2.1 AA):**
```
Run accessibility audit for $TICKET_KEY.

Scope: $CHANGED_FILES filtered to UI files (*.{tsx,jsx,vue,svelte,html}).

Check the WCAG 2.1 AA floor:
  1. Perceivable — alt text, color contrast (≥4.5:1 text, ≥3:1 UI), captions.
  2. Operable — keyboard reachable, focus order, focus visible, no keyboard traps.
  3. Understandable — labels on every input, error messages identify field, language set.
  4. Robust — valid ARIA, semantic HTML, no role mismatches.

Grep heuristics:
  - <img without alt= → P0
  - <button without text or aria-label → P0
  - onClick on <div> without role + keyboard handler → P1
  - placeholder-as-label (no <label>) → P1
  - color-only state signaling → P1
  - missing <html lang=> → P2
  - missing focus styles → P1

Return ONLY: {
  "audit":"a11y",
  "standard":"WCAG-2.1-AA",
  "p0":[...], "p1":[...], "p2":[...],
  "summary":"N P0, N P1, N P2"
}
```

**Agent 4 — HIPAA audit (only when HAS_PHI=true):**
```
Run HIPAA audit for $TICKET_KEY.

1. Read agent-sdlc/skills/hipaa-check/SKILL.md completely and follow it.
2. Scope: $CHANGED_FILES touching PHI surfaces (auth, patient data, audit logs).
3. Verify PHI handling, encryption at rest/in transit, audit log completeness, access controls.
4. Return P0/P1/P2 findings with HIPAA citation (e.g. §164.312(a)(2)(iv)).

Return ONLY: {
  "audit":"hipaa",
  "skill":"hipaa-check",
  "p0":[...], "p1":[...], "p2":[...],
  "summary":"N P0, N P1, N P2"
}
```

**Agent 5 — UI/UX Upgrade audit (only when APPLY:ui-ux-upgrade):**
```
Run a UI/UX upgrade audit for $TICKET_KEY using the ui-ux-pro-max skill.

1. Invoke the `ui-ux-pro-max` skill and have it review the following changed UI files:
   $CHANGED_FILES (filtered to *.tsx, *.jsx, *.css, *.scss)
2. Ask ui-ux-pro-max to evaluate:
   - Visual style consistency (typography hierarchy, spacing rhythm, color usage)
   - Whether the current palette/style matches the project's design direction
   - Missing UI patterns (hover states, loading skeletons, empty states, error states)
   - Any components that would benefit from a specific named upgrade (e.g., "replace plain <div> card with bento grid tile", "add glassmorphism surface to modal")
3. Rate each finding P1 (should upgrade — clear UX value) or P2 (nice to have).
   UI/UX audit NEVER produces P0 findings — it is advisory only and does not block the gate.
4. Return specific, actionable recommendations with file:line references.

Return ONLY: {
  "audit":"ui-ux-upgrade",
  "skill":"ui-ux-pro-max",
  "p1":[{"file":...,"line":...,"component":...,"recommendation":...}],
  "p2":[...],
  "summary":"N P1 upgrades, N P2 suggestions"
}
```

**Agent 6a — UX Critique (only when APPLY:ui-polish):**
```
Run a scored UX critique for $TICKET_KEY using the impeccable critique sub-command.

1. Invoke the `impeccable` skill with sub-command `critique` on the changed UI pages/routes:
   $CHANGED_FILES (filtered to app/**/page.tsx, app/**/layout.tsx, components/**/*.tsx)
   Command: /impeccable critique <target files>
2. `critique` scores the UI on UX heuristics (Nielsen's 10 + product-register rules) and
   returns a numeric score + P0/P1/P2/P3 findings per heuristic.
3. UX critique NEVER produces gate-blocking P0 — all findings are advisory.
4. Return the heuristic scores and findings.

Return ONLY: {
  "audit":"ux-critique",
  "skill":"impeccable critique",
  "score": 0-100,
  "p1":[{"heuristic":...,"file":...,"line":...,"issue":...,"fix":...}],
  "p2":[...], "p3":[...],
  "summary":"Score N/100. N P1, N P2, N P3 findings"
}
```

**Agent 6b — Pre-ship Polish (only when APPLY:ui-polish):**
```
Run a pre-ship UI polish pass for $TICKET_KEY using the impeccable polish sub-command.

1. Invoke the `impeccable` skill with sub-command `polish` on the changed UI files:
   $CHANGED_FILES (filtered to *.tsx, *.jsx, *.css, *.scss)
   Command: /impeccable polish <target files>
2. `polish` checks: visual hierarchy, spacing rhythm, micro-interactions (hover/focus/active),
   missing states (empty/loading/error/disabled), copy clarity, contrast, alignment.
3. Polish NEVER produces gate-blocking P0 — all findings are advisory P1/P2.
4. Apply P1 fixes directly; return P2 as suggestions only.

Return ONLY: {
  "audit":"ui-polish",
  "skill":"impeccable polish",
  "p1_fixed":[{"file":...,"line":...,"fix_applied":...}],
  "p2":[{"file":...,"line":...,"suggestion":...}],
  "summary":"N P1 fixed, N P2 suggestions"
}
```

**Agent 7 — Over-engineering audit (only when APPLY:ponytail-audit):**
```
Run a whole-repo over-engineering audit using ponytail-audit.

1. Invoke `ponytail:ponytail-audit` skill, scoped to the whole repo (not just $CHANGED_FILES).
2. Find: reinvented stdlib, unneeded dependencies, speculative abstractions, dead flexibility, unused config surface.
3. Advisory only — never produces P0, never blocks the gate.
4. Return ranked findings with file:line and a delete/simplify/replace recommendation.

Return ONLY: {
  "audit":"ponytail-audit",
  "skill":"ponytail-audit",
  "p2":[{"file":...,"line":...,"issue":...,"recommendation":...}],
  "summary":"N findings, whole-repo scope"
}
```

Each agent is read-only and scope-isolated. No cross-agent coordination needed.

### STEP 3 — Aggregate results

After all audits return, build the summary:

```json
{
  "ticket": "$TICKET_KEY",
  "wall_clock_seconds": 362,
  "audits": {
    "security":       {"skill":"security-check",  "p0":0, "p1":2, "p2":5, "p3":1, "skipped":false},
    "design":         {"skill":"desgin-audit",    "rules_failed":0, "skipped":false},
    "a11y":           {"standard":"WCAG-2.1-AA",  "p0":0, "p1":1, "p2":0, "skipped":false},
    "hipaa":          {"skill":"hipaa-check",     "p0":0, "p1":0, "p2":0, "skipped":true},
    "ui-ux-upgrade":  {"skill":"ui-ux-pro-max",          "p1":3, "p2":2, "skipped":false},
    "ux-critique":    {"skill":"impeccable critique",    "score":78, "p1":2, "p2":3, "skipped":false},
    "ui-polish":      {"skill":"impeccable polish",      "p1_fixed":2, "p2":4, "skipped":false}
  },
  "all_p0_findings": [],
  "blocking": false
}
```

The merge order is critical:
1. P0 from any audit blocks the PR gate
2. P1 from any audit must be addressed or explicitly waived
3. P2/P3 are tracked but do not block

### STEP 4 — Set gate flag

| Flag | Set true when |
|---|---|
| `AUDITS_PASSED` | zero P0 across all audits AND (HIPAA skipped OR HIPAA passed) |

If any audit returns a P0, set `AUDITS_PASSED=false` and surface the finding to the user. PR gate halts.

---

## Isolation rules (parallel-safe)

All audits are read-only — no file writes. Each audits a different concern:

| Audit | File scope | Write permission |
|---|---|---|
| Security | all files + env patterns | read-only |
| Design | UI files | read-only |
| A11y | UI files | read-only |
| HIPAA | auth + data + audit-log files | read-only |
| UI/UX Upgrade | UI files | read-only |

Design, A11y, UI/UX Upgrade, and UI Polish all touch UI files but check disjoint rules. Concurrent execution is safe — each compiles its own finding list independently. UI/UX Upgrade and UI Polish are advisory only (P1/P2, never P0) and never block the gate.

---

## Failure handling

| Situation | Action |
|---|---|
| One audit fails to dispatch | Re-dispatch that single audit; others keep their result |
| P0 from any audit | STOP. Surface P0 immediately. Do not auto-fix. |
| HIPAA skipped due to HAS_PHI=false but ticket touches patient data | User must re-run with HAS_PHI=true; surface warning |
| All audits return zero findings | Set `AUDITS_PASSED=true`; proceed to STEP 8 |
| Subagent returns malformed JSON | Re-prompt once; if still malformed, treat as `failed: -1` and surface |

---

## Outputs

Per audit: structured JSON return with severity-tagged findings.
Aggregate: the JSON shape above, written to `docs/$TICKET_KEY/parallel-audits-summary.json` and embedded in the Confluence evidence page.

The Confluence page references this summary; Jira comment links to the Confluence page (clickable link, not bare token — see jira-context hygiene rules).

---

## Common Mistakes

| Mistake | Fix |
|---|---|
| Dispatching audits sequentially across multiple messages | Issue all Agent calls in **one** message |
| Skipping HIPAA because no PHI label on ticket | Caller must inspect ticket body for patient data; surface warning when ambiguous |
| Auto-fixing P0 security findings | Security P0s require human review + credential rotation; never auto-apply |
| Treating P1 as P0 | Severity tiers are intentional; P1 = should fix, P0 = blocks gate |
| Running design audit on non-UI tickets | Filter by `CHANGED_FILES`; skip if no UI files touched |
| Aggregating before all audits return | Wait for full batch; partial aggregation causes race in flag state |
| Confusing audit skill (`desgin-audit` typo is the actual skill name) | The skill folder is misspelled intentionally — preserve the name in references |

---

## Quick Reference

```
Invoke: from jira-story-executor STEP 7.5 (replaces sequential security-check pass)
        or /parallel-audits $TICKET_KEY

Dispatch (single message, up to 7 Agent calls):
  Agent 1  → security-check skill        → security       (always run)
  Agent 2  → desgin-audit skill          → design          (UI files only)
  Agent 3  → WCAG 2.1 AA inline          → a11y            (UI files only)
  Agent 4  → hipaa-check skill           → hipaa           (HAS_PHI=true only)
  Agent 5  → ui-ux-pro-max skill         → ui-ux-upgrade   (UI files only, advisory P1/P2)
  Agent 6a → /impeccable critique        → ux-critique     (UI pages only, scored heuristic review)
  Agent 6b → /impeccable polish          → ui-polish       (UI files only, P1 auto-fix + P2 suggestions)

Aggregate → parallel-audits-summary.json + AUDITS_PASSED flag
Any P0 → blocks PR gate, surface immediately
UI/UX + Critique + Polish findings (P1/P2) → advisory, never block gate
impeccable polish P1 fixes → applied directly to source files (write permission)
```