# Interactive Implementation-Approach Artifacts

Use this pattern when several engineering teams need to understand and approve a cross-boundary implementation approach without a presenter. It is especially useful for versioning, release governance, compatibility, migration, security, and platform changes where one policy affects multiple repositories or deployment units.

## Primary shape

Build an evidence-bound, self-contained HTML artifact in this order:

1. **Decision at a glance** — state the selected approach in one sentence.
2. **Problem and stakes** — show the concrete failure modes the approach prevents.
3. **Scope boundary** — show what receives explicit governance and what inherits its parent identity.
4. **Alternatives compared** — explain why the recommendation wins without pretending alternatives have no strengths.
5. **Target architecture** — label each compatibility/deployment boundary with the control that owns it.
6. **Worked release or transaction example** — show one complete end-to-end instance.
7. **Change-scenario matrix or simulator** — let the reader switch between representative changes and see exactly which identities, controls, or owners change.
8. **Build/delivery flow** — show producer, artifact, verification, packaging, publication, promotion, and rollback.
9. **Runtime checks and failure behavior** — compare the correct boundary, fail early, and expose a useful signal.
10. **Ownership matrix** — distinguish team-owned sources, outputs, and gates.
11. **Dependency-ordered implementation sequence** — sequence controls without inventing dates or effort.
12. **Definition of Done** — require both visible identity and enforced behavior.
13. **Alignment decisions** — list only the decisions the audience owns.
14. **Plain-language glossary** — normalize overloaded terms.

Keep the claim register, source inventory, and detailed evidence machinery outside the audience artifact.

## Scenario simulator pattern

Use a simulator when readers are likely to confuse which boundary changes. Good scenario families include:

- presentation-only or UI-only change;
- backward-compatible feature;
- breaking contract change;
- persisted-schema change;
- independently deployed dependency change;
- rebuild with identical human-readable version but different bytes.

For each scenario, show:

| Surface | Before | After | Why it changes or stays fixed |
|---|---|---|---|

The static HTML must contain a meaningful default scenario. JavaScript may switch scenarios, but it must not be the only source of the core explanation.

## Dual-format delivery

Use interactive HTML as the primary artifact when diagrams, navigation, progressive disclosure, or scenario controls improve comprehension. Add a PDF fallback when the document will be printed, attached to tickets, or reviewed where HTML sharing is inconvenient.

Treat screen and print as separate rendering targets, while preserving the user-approved visual direction across them:

1. Add a dedicated `@media print` block.
2. **Theme parity is the default.** If the user asks for a dark or darker artifact, keep the PDF dark too. Do not silently convert the print/PDF representation to white because printing conventions usually favor light pages. Use `print-color-adjust: exact` plus explicit dark backgrounds, borders, and light text for `html`, `body`, cards, code blocks, callouts, and badges.
3. Convert a dark artifact to a light PDF only when the user explicitly asks for a light or ink-saving print variant. In that case, override every explicit light-on-dark color such as metric values, callouts, muted body copy, tags, status text, and code syntax. Changing only the background is insufficient.
4. Hide interactive-only controls in print, but keep the default scenario and all decision-critical content.
5. Render representative PDF pages to images and inspect them. The first page must visibly match the requested theme, and a dense interior page must preserve text/code contrast. Do not trust successful PDF generation as proof of readable output.
6. If Chromium produces an oversized PDF, compress a temporary output with Ghostscript and keep the verified compressed result:

```bash
chromium --headless --no-pdf-header-footer \
  --print-to-pdf=artifact.uncompressed.pdf artifact.html

gs -sDEVICE=pdfwrite -dCompatibilityLevel=1.4 \
  -dPDFSETTINGS=/ebook -dNOPAUSE -dQUIET -dBATCH \
  -sOutputFile=artifact.pdf artifact.uncompressed.pdf
```

## Responsive and diagram verification

- Validate that every top-level section has exactly one matching navigation anchor in rendered order.
- Verify at desktop and narrow mobile widths.
- Check `document.body.scrollWidth <= document.body.clientWidth`; local horizontal scrolling is acceptable only inside an explicitly scrollable diagram or table.
- For SVG diagrams, compare the diagram container's client width and scroll width. If a presentation-width SVG is only slightly wider than the desktop content area, scale it down instead of forcing unnecessary horizontal scrolling.
- Exercise at least two interactive scenarios and inspect the browser console for errors.
- Render and inspect at least the first PDF page and one dense interior page.

## Evidence labels

Use visible labels that distinguish:

- current source-review baseline;
- proposed target behavior;
- illustrative example values;
- external validation still required.

Do not turn the artifact into a wall of disclaimers. Put the boundary once near the beginning and once in the footer, then label only claims whose status would otherwise be ambiguous.
