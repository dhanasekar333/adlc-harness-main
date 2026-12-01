# Accessibility checklist (auditor, AUDIT: a11y; WCAG 2.2 AA; UI tickets)

> **Not ported from v1.** The v1 accessibility check was a third-party plugin, so there was nothing to copy. This checklist is written from the
> WCAG 2.2 Level A and AA success criteria (SC numbers are given so findings can cite them). Review it and adjust it to your project's standard.

## How the auditor uses this
- Check only what the change set touches: new or changed components, pages, forms and styles. Cite `file:line` with quoted evidence for every finding.
- Judge from the code and the markup. A criterion that can only be judged in a running browser (real contrast on a gradient, screen-reader output)
  is not a pass: say so in `report_markdown` as "needs a manual check" and do not invent a finding.
- Severity (see `severity-and-verdicts.md`): a barrier that stops an assistive-technology user completing a task (no accessible name on a control, a
  keyboard trap, an unlabeled form field, content only reachable by mouse) = **P1**. Other failures of an A or AA criterion = **P2**. Polish and
  best-practice gaps = **P3**. This audit has no P0 findings.
- Verdict: return `CLEAR` unless there is a P0. The orchestrator applies `gates.block_p1` to P1 findings; P2 and P3 are listed and never block.
- Write the report to `docs/<KEY>/a11y-report.md` (via `report_markdown`).

## 1. Perceivable
- [ ] **1.1.1 Non-text content:** every `<img>` has `alt` (empty `alt=""` only when purely decorative); icon-only buttons and links have a text alternative
- [ ] **1.3.1 Info and relationships:** semantic landmarks (`header`, `nav`, `main`, `footer`) and a logical heading order; lists are lists; tables have headers
- [ ] **1.3.1 / 3.3.2 Form labels:** every input has a programmatically associated `<label>` (or `aria-label` / `aria-labelledby`); a placeholder is not a label
- [ ] **1.3.5 Identify input purpose:** inputs collecting personal data use the right `autocomplete` value
- [ ] **1.4.1 Use of color:** state and meaning are not conveyed by color alone (error, selected, required, link vs text)
- [ ] **1.4.3 Contrast (minimum):** text contrast at least 4.5:1 (3:1 for large text) against its background
- [ ] **1.4.11 Non-text contrast:** UI component boundaries, focus indicators and meaningful graphics at least 3:1
- [ ] **1.4.4 / 1.4.10 Resize and reflow:** no fixed pixel heights that clip text at 200% zoom; content reflows at 320px width without horizontal scroll
- [ ] **1.4.12 Text spacing:** no rules that break when line, letter or paragraph spacing is increased
- [ ] **1.4.13 Content on hover or focus:** tooltips and popovers can be dismissed, hovered over, and stay until dismissed

## 2. Operable
- [ ] **2.1.1 Keyboard:** every interactive element is reachable and usable with the keyboard; no `div` or `span` with only a click handler (use `button`, `a`)
- [ ] **2.1.2 No keyboard trap:** focus can always move out of modals, menus and widgets (Escape closes dialogs; focus returns to the trigger)
- [ ] **2.4.1 Bypass blocks:** a skip link or landmark structure lets keyboard users skip repeated navigation
- [ ] **2.4.3 Focus order:** tab order follows the visual and logical order; no positive `tabindex` values
- [ ] **2.4.4 Link purpose:** link text makes sense out of context ("Read the report", not "click here")
- [ ] **2.4.6 Headings and labels:** headings and labels describe their topic or purpose
- [ ] **2.4.7 Focus visible:** a visible focus indicator on every focusable element; `outline: none` is never used without a replacement
- [ ] **2.4.11 Focus not obscured (minimum) (new in 2.2):** a focused element is not entirely hidden by sticky headers, footers or banners
- [ ] **2.2.2 Pause, stop, hide:** auto-playing or auto-updating content over 5 seconds can be paused, stopped or hidden
- [ ] **2.5.3 Label in name:** the accessible name of a control contains its visible text
- [ ] **2.5.7 Dragging movements (new in 2.2):** anything done by dragging also has a single-pointer alternative
- [ ] **2.5.8 Target size (minimum) (new in 2.2):** pointer targets are at least 24 by 24 CSS pixels (or have enough spacing)
- [ ] **Reduced motion (best practice):** animations respect `prefers-reduced-motion`

## 3. Understandable
- [ ] **3.1.1 Language of page:** `<html lang="...">` is set
- [ ] **3.2.1 / 3.2.2 On focus and on input:** focusing or changing a field never triggers an unexpected change of context
- [ ] **3.2.6 Consistent help (new in 2.2):** help or contact mechanisms appear in the same place across pages
- [ ] **3.3.1 Error identification:** errors are described in text, not only by color or an icon
- [ ] **3.3.2 Labels or instructions:** required fields and expected formats are stated before submission
- [ ] **3.3.3 Error suggestion:** an error message says how to fix the problem where that is known
- [ ] **3.3.7 Redundant entry (new in 2.2):** information already entered in the same flow is not asked for again
- [ ] **3.3.8 Accessible authentication (minimum) (new in 2.2):** login does not depend on a cognitive test; paste and password managers are allowed

## 4. Robust
- [ ] **4.1.2 Name, role, value:** custom widgets expose the right role, accessible name and state (`aria-expanded`, `aria-selected`, `aria-checked`, `aria-current`)
- [ ] **ARIA only when native elements cannot do it:** no redundant or conflicting roles; `aria-hidden` is never set on a focusable element
- [ ] **Errors tied to fields:** error text is linked to its field with `aria-describedby` (and `aria-invalid="true"` when invalid)
- [ ] **4.1.3 Status messages:** results, errors and progress that appear without a focus change are announced (`role="status"`, `role="alert"` or `aria-live`)
- [ ] **Valid, unique ids:** `id` values are unique, and every `for`, `aria-labelledby` and `aria-describedby` points at an id that exists

## Not judged from code (list as "needs a manual check" in the report when relevant)
Screen-reader announcement order; real contrast over images or gradients; zoom behaviour in a real browser; voice-control and switch access.
