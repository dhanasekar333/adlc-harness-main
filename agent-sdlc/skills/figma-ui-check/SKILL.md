---
name: figma-ui-check
description: Use when asked to verify, compare, or QA a running app's UI against its Figma design — checking padding, spacing, line-height, text/background color, font-family, font-size, font-weight, and overall visual fidelity. Triggers on requests like "check this against Figma", "does the UI match the design", "figma design comparison", "verify the design", "UI design QA", or when invoked by jira-story-executor with a story_id whose issue links a Figma design.
---

# Figma UI Check (Design-vs-Live Comparison)

## Overview

Verifies that a running app's UI matches its Figma design. For each mapped
element this skill pulls the Figma spec, reads the live element's computed CSS,
and compares them **property-by-property** (size, spacing, color, typography),
plus a **full-page pixel-diff** as a visual backstop.

It is a *verification* skill — it never edits the app or the design. It reports
where the live UI diverges from Figma and gates pass/fail.

**The deterministic work (color distance, tolerance bands, pixel diffing,
verdict, report) lives in `scripts/`. This skill orchestrates the Figma MCP and
Playwright MCP tools, assembles raw observations, and shells out to the scripts.
Do not eyeball numbers or compute ΔE yourself — feed values to the scripts.**

---

## Inputs (two modes)

| Mode | Invocation | Figma source | Route(s) |
|------|-----------|--------------|----------|
| **Standalone** | `/figma-ui-check <figma-url> <route>` | Figma file/node URL from the arg | route from the arg |
| **Story-driven** | via `jira-story-executor <story_id>`, or a full issue body in context | resolve the Figma link from the issue body | resolve the route from story context |

In story-driven mode, if no Figma URL can be resolved from the issue body, stop and ask the user for the Figma link rather than guessing.

---

## Prerequisites

- **Figma MCP server** must be connected. Connect it once in Claude Code →
  Settings → MCP servers (the Figma connector / `https://mcp.figma.com`), then
  authenticate. No token goes in `.env` — auth is handled by the MCP connector.
  The tools this skill calls are already allow-listed in `.claude/settings.json`:
  - `mcp__claude_ai_Figma__get_design_context` — resolved style values for a node
  - `mcp__claude_ai_Figma__get_variable_defs` — design-token (variable) values
  - `mcp__claude_ai_Figma__get_metadata` — child-layer tree (manifest generation)
  - `mcp__claude_ai_Figma__get_screenshot` — reference image for the pixel-diff

  Verify connectivity with `mcp__claude_ai_Figma__get_metadata` before starting;
  if it errors with "tool not found" / auth error → stop and tell the user to
  connect the Figma MCP server.
- **Playwright MCP** for navigation, computed styles, and screenshots.
- The live app runs via **`npm run dev` from `frontend/`** (Next.js, default port 3000).
- Optional: `pixelmatch` + `pngjs` for the pixel-diff backstop. If absent, the
  property-level checks still run and the pixel-diff is reported as skipped.

---

## Process Flow

```
1. Resolve inputs        → figma node/url + route(s)  (standalone args OR story context)
2. Load/Create manifest  → figma-checks/<page>.json   (draft + review on first run)
3. Boot live app         → npm run dev in frontend/, wait for port
4. Gather FIGMA specs    → get_design_context + get_variable_defs per node
                         → get_screenshot per node + full page
5. Gather LIVE styles    → Playwright: navigate, locate selector,
                           getComputedStyle + bounding box, screenshot
6. Compare               → scripts/compare.mjs (property-level)
                         → scripts/pixel-diff.mjs (full-page backstop)
7. Report                → scripts/report.mjs (markdown + console + exit code)
```

---

## Step 1 — Resolve inputs

- **Standalone:** first arg is the Figma URL (extract the file key + `node-id`),
  second arg is the route to check (e.g. `/request/123`).
- **Story-driven:** load story context from the issue body; find the Figma link
  (look for a `figma.com` URL) and the route/page the story touches.

Derive a stable `<page>` label (e.g. `request-detail`) used for the manifest and
report filenames.

---

## Step 2 — Load or create the mapping manifest

The manifest maps Figma nodes to live DOM elements:

```json
[
  { "node": "123:45", "route": "/request/123", "selector": "button.decision-approve" },
  { "node": "123:46", "route": "/request/123", "selector": "h1.request-title" }
]
```

- **If `figma-checks/<page>.json` exists** → load it and proceed silently.
- **If it does not exist** → generate a draft, then STOP for review:
  1. `get_metadata` on the Figma node to enumerate child layers (name, type, text).
  2. Navigate the live route with Playwright and take an accessibility snapshot.
  3. For each Figma layer, propose a `{ node, route, selector }` by matching the
     layer's text + role against the live snapshot. Prefer stable selectors
     (data-testid, semantic role, unique class) over brittle nth-child paths.
  4. Write the draft to `figma-checks/<page>.json`.
  5. **Stop and ask the user to review/correct the selectors before the first
     comparison run.** Do not proceed to comparison on the same turn.

---

## Step 3 — Boot the live app

- Start `npm run dev` from `frontend/` (background). Load `.env`/`.env.local`
  for `BASE_URL`; default `http://localhost:3000`.
- Wait until the port responds before navigating. If the app fails to boot or
  the route 404s → abort with an actionable message. **Never emit a false pass.**

---

## Step 4 — Gather Figma specs (per node)

For each unique node in the manifest:
- `get_design_context` and `get_variable_defs` to obtain resolved style values.
- Extract into a normalized object using these keys (omit any not present):
  `width, height, fontSize, lineHeight, letterSpacing, fontFamily, fontWeight,
  color, backgroundColor, borderColor, paddingTop, paddingRight, paddingBottom,
  paddingLeft`.
- `get_screenshot` of the full frame (and per-node if useful) → save PNG for the
  pixel-diff and annotated output.

Colors may come back as hex, `rgb()`, or Figma fill objects `{r,g,b}` (0–1) —
pass them through as-is; `compare.mjs` normalizes them.

---

## Step 5 — Gather live computed styles (per element)

For each manifest entry, with Playwright on the resolved route:
- Locate the `selector`. If it matches **0 or >1** elements, mark the element
  `status: "SELECTOR_AMBIGUOUS"` and continue (do not crash the run).
- Read computed styles for the same keys via `getComputedStyle`, e.g.:

```js
const el = document.querySelector(SELECTOR);
const cs = getComputedStyle(el);
const r = el.getBoundingClientRect();
return {
  width: r.width, height: r.height,
  fontSize: cs.fontSize, lineHeight: cs.lineHeight, letterSpacing: cs.letterSpacing,
  fontFamily: cs.fontFamily, fontWeight: cs.fontWeight,
  color: cs.color, backgroundColor: cs.backgroundColor, borderColor: cs.borderColor,
  paddingTop: cs.paddingTop, paddingRight: cs.paddingRight,
  paddingBottom: cs.paddingBottom, paddingLeft: cs.paddingLeft,
};
```

- Take a full-page screenshot (and per-element screenshots for annotation).
- If a Figma node can't be read, mark that element `status: "FIGMA_NODE_MISSING"`.

---

## Step 6 — Compare

Assemble an **observations JSON** and run the comparator:

```json
{
  "config": { "pxTolerance": 1, "colorDeltaE": 2, "lineHeightTolerance": 0.05, "skip": [] },
  "elements": [
    {
      "name": "Approve button", "node": "123:45", "selector": "button.decision-approve",
      "status": "ok",
      "figma": { "fontSize": 16, "color": "#0066CC", "paddingLeft": 24 },
      "live":  { "fontSize": "16px", "color": "rgb(10,111,212)", "paddingLeft": "20px" }
    }
  ]
}
```

Merge `figma-checks/config.json` (if present) into `config`. Then:

```bash
node agent-sdlc/skills/figma-ui-check/scripts/compare.mjs observations.json > results.json
```

Full-page visual backstop (writes a diff heatmap):

```bash
node agent-sdlc/skills/figma-ui-check/scripts/pixel-diff.mjs \
  figma-page.png live-page.png figma-checks/reports/<page>-<date>-diff.png 2 > pixel.json
```

(Write `observations.json`, the screenshots, and intermediate JSON to the
scratchpad or `figma-checks/reports/`.)

---

## Step 7 — Report

```bash
node agent-sdlc/skills/figma-ui-check/scripts/report.mjs \
  results.json figma-checks/reports/<page>-<date>.md pixel.json "<page>"
```

This:
1. writes the markdown report (per-element/per-property table + verdict + diff image),
2. prints a console summary,
3. exits **non-zero** if any element or the pixel-diff failed (CI gate).

Then, for the **annotated screenshot**: take the live full-page screenshot and
draw labeled boxes over the failing elements' bounding boxes (use Playwright to
overlay, or note their coordinates in the report). Surface the final
`RESULT: PASS/FAIL` line to the user.

---

## Tolerances (defaults, all overridable via `figma-checks/config.json`)

| Property class | Default |
|----------------|---------|
| size / spacing / font-size / letter-spacing | ±1px |
| color | ΔE2000 < 2 |
| line-height | ±0.05 (unitless ratio) |
| font-family / font-weight | exact |
| full-page pixel-diff | < 2% differing pixels |

Use the per-property `skip` list for properties that legitimately differ from
the design (so they don't produce failures).

---

## Error handling summary

| Condition | Behavior |
|-----------|----------|
| Figma node not found / no access | element `status: FIGMA_NODE_MISSING`, fail it, continue others |
| Selector matches 0 or >1 elements | element `status: SELECTOR_AMBIGUOUS`, prompt manifest fix |
| App won't boot / route 404 | abort the run — never emit a false pass |
| Figma MCP unavailable | hard stop with setup hint |
| pixelmatch/pngjs missing | property checks still run; pixel-diff reported as skipped |

---

## Out of scope

Generating/editing Figma designs; auto-fixing the app; multi-breakpoint matrix
runs (single viewport per run); interaction/animation states.

---

## When run from `/sdlc` (stage `figma`)

Only runs when `facts.has_figma` is true (otherwise `gates.py` reports `na`). Differences from standalone use:
- Figma URL and route come from `docs/<KEY>/state.json` (`context.REMOTE_LINKS`), not from arguments.
- Resolve script paths from the plugin root (`${CLAUDE_PLUGIN_ROOT}/skills/figma-ui-check/scripts/`), not `agent-sdlc/...`.
- Copy the final report and diff image into `docs/<KEY>/evidence/`.
- Record the result, never a prose "pass": `echo '{"status":"pass|fail","reason":"..."}' | python "${CLAUDE_PLUGIN_ROOT}/scripts/record_summary.py" --key <KEY> --kind figma`
  (`status` is `pass` only when `report.mjs` exited 0). This writes `docs/<KEY>/figma-summary.json`, which `gates.py` reads for `FIGMA_CHECK_PASSED`.
