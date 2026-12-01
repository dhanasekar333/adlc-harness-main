# Design audit checklist (auditor, AUDIT: design; UI tickets)

> Ported from the former v1 design audit skill (git tag `v2-before-v1-removal` has the original): inputs, the token-detection phase, the hygiene checks, the report layout and the rules are verbatim, with two
> documented edits (references to other v1 audits point at the v2 ones). The v1 "companion skills" section was dropped: structural findings
> (misplaced components, auth logic in layouts, hardcoded routes) are judged against `frontend-structure.md` by the reviewer (`AXIS: quality`).

## How the auditor uses this
- Cite the exact `file:line` for every finding. Put the report in `report_markdown`; it is written to `docs/<KEY>/design-report.md`.
- Severity mapping from the v1 tiers: 🔴 FAIL = **P1**, 🟡 WARN = **P2**, 🟢 NOTE = **P3**.
- Verdict: return `CLEAR` unless there is a P0 (this audit normally has none). Do not return `NEEDS REVIEW` for WARN or FAIL: the orchestrator applies
  `gates.block_p1` to P1 findings, and P2 and P3 findings are listed in the PR and never block it. The PASS / WARN / FAIL scorecard stays in
  `report_markdown` as information.
- Compare against the approved mockup (`docs/<KEY>/mockup.html`) and, only if `facts.has_figma`, the Figma frame.

## Additional v2 checks (from the earlier short checklist)
Design tokens used instead of raw hex or px where a token exists; spacing and type scales; consistent component states (hover, focus, disabled,
loading, empty, error); responsive at 375 / 768 / 1280; matches the approved mockup; no layout shift.

---

## Inputs

- The codebase (read access). Required.
- Screenshots — pass a directory path (default: `./screenshots/` if present). Optional. When present, some patterns (rounded corner consistency, shadow usage) are easier to verify visually.
- Optional: a token file (`tailwind.config.*`, `theme.ts`, `tokens.json`, `globals.css` with CSS variables). When present, treat it as the token source of truth — anything outside it is suspect.

If no token file is found, the audit still runs — it flags hard-coded values as candidates for token extraction rather than as violations of a specific contract.

## Phase 1: Detect the token system

Before flagging violations, find what the token system *is* (if any):

1. **Search for token sources** (in order):
   - `tailwind.config.*`, `tailwind.config.ts`, `tailwind.config.js`
   - `theme.ts`, `theme.js`, `tokens.ts`, `tokens.json`
   - `globals.css` with CSS custom properties (`--color-*`, `--space-*`, `--font-*`)
   - `styles/tokens.css`, `design-tokens.*`
   - Any file referenced as the theme root in `package.json` or build config
2. **Extract the declared tokens** — colors, font sizes/weights, spacing scale, border radii, shadows, motion durations.
3. **Note the base unit** for spacing (usually 4 or 8 px) by inspecting the spacing scale.
4. **Note named component classes** if a design system library is in use (e.g., shadcn, MUI, Mantine, Chakra).

If no token system is found, the audit falls back to **flagging candidates for token extraction** rather than violations.

## Phase 2: Audit the implementation

Run these checks. For every finding, cite `file:line`.

### 2a. Color hygiene

| Check | How |
|---|---|
| **Hard-coded hex colors** | Grep for `#[0-9a-fA-F]{3,8}` outside the token file. Each match is a candidate for token extraction. |
| **Hard-coded `rgb()` / `rgba()` / `hsl()`** | Grep for `\b(rgb\|rgba\|hsl\|hsla)\s*\(`. Each match is a candidate. |
| **Hard-coded named colors** | Grep for `\b(red\|blue\|green\|black\|white\|gray\|grey\|yellow\|orange\|purple\|pink\|brown)\s*[:;,)]`. CSS named colors in JSX/CSS often should be tokens. |
| **Arbitrary Tailwind color values** | Grep for `bg-\[#`, `text-\[#`, `border-\[#` — these bypass the theme. |
| **Inline `style={{ color / backgroundColor }}`** | Grep for `style=\{?\{[^}]*(color\|backgroundColor\|borderColor)[^}]*\}\}?`. |

**Severity:** Hard-coded colors that appear in multiple files suggest a missing token. Single-file occurrences may be one-offs but should still be flagged.

### 2b. Typography hygiene

| Check | How |
|---|---|
| **Hard-coded font sizes** | Grep for `font-size:\s*\d+px`, `text-\[\d+px\]`, `text-\d+xl\b`, inline `style={{fontSize`. |
| **Hard-coded font weights** | Grep for `font-weight:\s*\d+`, `font-\[?\d+\]?` (Tailwind). Numeric weights outside the token scale are candidates. |
| **Hard-coded font families** | Grep for `font-family`. Any face not in the token file is suspect. |
| **Hard-coded line-height** | Grep for `line-height:\s*\d+px`, `leading-\[\d+`. |
| **Hard-coded letter-spacing** | Grep for `letter-spacing:\s*`, `tracking-\[`. |

### 2c. Spacing hygiene

| Check | How |
|---|---|
| **Arbitrary padding/margin/gap** | Grep for `p-\[\d`, `m-\[\d`, `gap-\[\d`, `space-\[\d`, `px-\[\d`, `py-\[\d`. Tailwind arbitrary spacing values. |
| **Off-scale spacing values** | When the scale is known (e.g., base 4 with steps 4/8/12/16/20/24...), flag any value not on the scale. |
| **Inline `style={{ padding / margin / gap }}`** | Grep for inline numeric style props for spacing. |

### 2d. Border radius hygiene

| Check | How |
|---|---|
| **Arbitrary radii** | Grep for `rounded-\[\d`, `border-radius:\s*\d+px`, `radius-\[\d`. |
| **Mixed sharp and round** | Per file, collect distinct `border-radius` values. Coexistence of `0` and `>0` on adjacent chrome is a consistency issue. |

### 2e. Shadow hygiene

| Check | How |
|---|---|
| **Inline `box-shadow`** | Grep for `box-shadow:`, `shadow-\[`. |
| **Tailwind arbitrary shadows** | Grep for `shadow-\[`. |

### 2f. Motion hygiene

| Check | How |
|---|---|
| **Inline transition-duration** | Grep for `transition-duration:`, `duration-\[\d`. |
| **Inline animation-duration** | Grep for `animation-duration:`, `animate-\[`. |
| **Custom cubic-bezier** | Grep for `cubic-bezier\(`. |
| **Reduced-motion handling** | Grep for `prefers-reduced-motion`. Apps with non-trivial motion that don't honor it is a finding. |

### 2g. Component pattern checks

- **Placeholder-as-label** — form inputs that use `placeholder` without a `<label>` or `aria-label`.
- **Color-only state signaling** — buttons/links that communicate state with color alone (no icon, no text). Grep for color changes without accompanying structural change.
- **Mixed icon libraries** — count distinct icon-library imports (`lucide-react`, `heroicons`, `react-icons`). >1 is a consistency issue.
- **Mixed CSS approaches** — coexistence of Tailwind classes, CSS modules, inline `style`, and styled-components in the same component family.

## Phase 3: The Report

### Headline

One paragraph. What does the codebase look like in terms of design-system maturity? Is there a token system in use, are most values flowing through it, or is everything hard-coded?

### Token Source

| Item | Found at |
|---|---|
| Token file | `path/to/tokens.ts` |
| Spacing base unit | 4 (steps: 4/8/12/16/20/24) |
| Color palette | `colors.blue[500]`, `colors.gray[100-900]`, … |
| Typography scale | `text.xs/sm/base/lg/xl/2xl/3xl` |
| Defined components | `Button`, `Input`, `Card`, … (count) |

If no token file found, state that explicitly.

### Hygiene Scorecard

| Category | Hard-coded values | Files affected | Notes |
|---|---|---|---|
| **Colors** | N | N | Most common: `bg-[#f5f5f5]` (12 occurrences) |
| **Typography** | N | N | Most common: `text-[14px]` (8 occurrences) |
| **Spacing** | N | N | … |
| **Border radius** | N | N | … |
| **Shadows** | N | N | … |
| **Motion** | N | N | … |
| | | | |
| **Overall** | **PASS / WARN / FAIL** | | <one-line verdict> |

Verdict tiers:
- **PASS** — token system exists, fewer than 10 hard-coded values total across the codebase, no consistency violations
- **WARN** — token system exists but has gaps (10–50 hard-coded values), or moderate consistency issues
- **FAIL** — no token system found AND many hard-coded values, OR serious consistency violations (mixed shadow strategies, mixed radius scales), OR accessibility-impacting findings (no reduced-motion, placeholder-as-label widespread)

### Findings Detail

One row per finding, grouped by category. Compact:

| Severity | Category | Location | Value | Recommended token |
|---|---|---|---|---|
| 🟡 WARN | Color | `src/components/Foo.tsx:42` | `#f5f5f5` | `gray.100` |
| 🟡 WARN | Spacing | `src/pages/Bar.tsx:18` | `gap: 13px` | use `gap-3` or `gap-4` |
| 🔴 FAIL | Motion | (no occurrences) | — | add `prefers-reduced-motion` handling |
| ... | | | | |

Severity tier:
- 🔴 **FAIL** — accessibility-impacting, broad consistency break, or systematic gap
- 🟡 **WARN** — single-file or low-impact hygiene gap; should be tokenized
- 🟢 **NOTE** — informational; pattern is acceptable but worth knowing

### Patterns

Systemic issues indicating a process gap, not isolated mistakes:

- "Hard-coded hex values appear in 17 components — token extraction is the missing step"
- "Every form uses placeholder-as-label — accessibility regression"
- "Three icon libraries in use (`lucide-react`, `react-icons`, inline SVGs) — pick one"

### Recommended Next Actions

Priority-ordered. Each names the finding, the file:line, and the suggested fix (e.g., "extract to `tokens.colors.gray.100`", "replace with `rounded-md`", "wrap with `motion-safe:` variant").

## Rules

**NEVER:**

- Invent a token system to cite against. If no token file exists, report findings as *candidates for tokenization*, not *violations of a contract*.
- Re-audit accessibility comprehensively — the a11y audit (`AUDIT: a11y`) does that. Check only the hygiene items in Phase 2g that overlap (placeholder-as-label, color-only state, reduced-motion).
- Audit code quality in general — the code-quality review (`reviewer`, `AXIS: quality`) does that.

**ALWAYS:**

- Cite the exact `file:line` for every finding.
- Group findings by category so the user can prioritize per area.
- Tell the user when no token system is found — that is the headline finding, not a missing detail.
- If multiple token sources exist (e.g., `tailwind.config.ts` and `theme.ts`), pick the most authoritative one and note the conflict.

---

## Flow diagram palette (scripts/diagram.py)
Fill #EEF4FF, stroke #3B5BDB, text #1F2937, decision fill #FFF4E5. Rendered SVGs use these fixed colours in every theme.
