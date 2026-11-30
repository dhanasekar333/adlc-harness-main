# Standalone HTML/PDF Verification Runbook

Use this after authoring a self-contained stakeholder artifact and before claiming delivery.

## 1. Structural verification

- Parse the HTML and enumerate every top-level `<section id="...">`.
- Verify navigation anchors have set and order equality with those sections.
- Reject duplicate IDs, unresolved placeholders, and unexpected external assets.
- Run the stakeholder artifact validator when available.

## 2. Browser verification over localhost

Prefer a temporary localhost server instead of opening the artifact via `file://`:

```bash
python3 -m http.server 18717 --bind 127.0.0.1
```

Why: browser security-origin warnings from `file://` can pollute console evidence even when the artifact itself is correct. Stop the server after review.

Verify:

- first viewport makes the decision/action unmistakable;
- one real navigation click lands on the intended section;
- one interactive control changes visible state and selected-state semantics;
- progressive-disclosure controls remain usable;
- final browser reload has no console errors or warnings;
- accessibility and best-practice audits are green enough for the artifact's audience.

Add a data-URI favicon when the artifact has no packaged icon to avoid a meaningless `/favicon.ico` 404:

```html
<link rel="icon" href="data:,">
```

### Cache and anchor-screenshot pitfalls

After patching rendered HTML or inline SVG, do not judge the change from an already-loaded browser tab. Force a cache-busted reload, for example `artifact.html?v=2`, and verify the live DOM contains the new text or geometry before taking the screenshot.

Headless Chromium may capture before a URL hash has completed anchor scrolling. If a `#section-id` screenshot still shows the hero, do not treat it as proof that navigation failed. Load the page, disable smooth scrolling for the verification step, move the target into view explicitly, and confirm its top position before capturing:

```js
document.documentElement.style.scrollBehavior = 'auto';
window.scrollTo(0, document.querySelector('#section-id').offsetTop);
document.querySelector('#section-id').getBoundingClientRect().top;
```

A valid section capture requires both the fresh DOM and the expected viewport position.

## 3. Desktop and mobile overflow

Check page-wide overflow explicitly:

```js
document.documentElement.scrollWidth > document.documentElement.clientWidth
```

For wide diagrams on mobile, page-wide overflow must be false while the diagram container may scroll intentionally:

```js
({
  pageOverflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
  diagramClient: diagram.clientWidth,
  diagramScroll: diagram.scrollWidth
})
```

If a wide child forces the whole page wider, add `min-width: 0` to the grid/flex content column and keep horizontal scrolling on the diagram card itself. This is especially common when an inline SVG has a deliberate `min-width`.

Inspect at least:

- desktop hero/decision viewport;
- final approval/action section;
- mobile hero around 390 × 844;
- mobile wide-diagram containment.

## 4. PDF rendering

Treat PDF as a separate rendering target:

- use explicit `@media print` backgrounds, colors, borders, and `print-color-adjust`;
- print to the requested paper size;
- verify metadata, page count, encryption state, and tagged status where available;
- extract text and assert the decision, approval request, evidence-boundary footer, and companion reference are present;
- render all pages to low-resolution images and assemble a contact sheet;
- visually inspect every page for blanks, clipping, unreadable contrast, split cards, and awkward continuation pages.

A section may continue onto another page when it cannot fit as a unit, but individual scenario cards, approval items, and critical callouts should not split.

## 5. Evidence-boundary and secret checks

Before delivery, assert that:

- current findings, proposed controls, and external acceptance gates are visibly distinct;
- illustrative values are labeled illustrative;
- the artifact does not imply implementation, production, hardware, regulatory, or client acceptance without evidence;
- placeholder and secret-pattern scans return clean results.

Record the checks in an acceptance-review artifact. The review should state both what is accepted and what the acceptance does not mean.
