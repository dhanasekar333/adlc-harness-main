# Third-party plugin dependencies in v1 and their v2 replacements

| External plugin / skill | Where used (v1) | Behaviour it provided | v2 replacement | Remaining gap |
| --- | --- | --- | --- | --- |
| `superpowers:brainstorming` | `skills/brainstorm` (Phase 2-3) | Interactive deep exploration of the idea | `planner` agent (pass 1 clarifying questions, asked in the main thread) via `sdlc-plan` | Less open-ended exploration. v2 asks targeted questions only |
| `superpowers:requesting-code-review` | `skills/code-review` STEP 2 | Structured review request | `reviewer` agent (AXIS quality and AXIS spec) via `sdlc-review` | None |
| `superpowers:subagent-driven-development` | v1 commands (mentioned) | Task-per-subagent execution | `implementer` agent per task via `sdlc-implement` | None |
| `ponytail:ponytail-review` | `skills/code-review` STEP 2.5 | Diff-scoped over-engineering pass | One line added to the `reviewer` (quality axis) (reinvented stdlib, needless deps, speculative abstraction) | Less detailed than the original |
| `ponytail` (lazy-first rules) | `skills/implement-code` | YAGNI-first implementation rules | "Keep it small (YAGNI)" section added to `implementer` | None |
| `ponytail:ponytail-audit` | `skills/parallel-audits` (opt-in, whole repo) | Periodic whole-repo over-engineering scan | None | **Gap:** no whole-repo audit in v2 (advisory, opt-in). Not implemented |
| `impeccable` (`/impeccable audit`) | `skills/parallel-checks` Agent 9 | a11y plus responsive audit on UI files | `auditor` agent (AUDIT a11y and AUDIT design) with `references/a11y-checklist.md` and `design-checklist.md` | Not a visual or rendered audit. It reads code only |
| `ui-ux-pro-max` | `skills/ui-mockup` | Chooses a design direction (styles, palettes, fonts) | `mockup-builder` uses the project's own design tokens | **Gap:** no design-direction generator. Mockups follow existing tokens, which suits a project with a design system |
| `artifact-design` | `skills/ui-mockup` | Generates the polished HTML mockup | `mockup-builder` (self-contained HTML, states, 3 breakpoints) | Less visual polish, no remote assets by design |
| `vercel:*`, other plugins | forbidden by v1 rule 0 | n/a | n/a | None |

The v1 skills that referenced these plugins (`brainstorm`, `code-review`, `ui-mockup`, `parallel-*` and others) were deleted together with the v1 commands.
git tag `v2-before-v1-removal` has them. No file in the plugin references these third-party plugins any more.
