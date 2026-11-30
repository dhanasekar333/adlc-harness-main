# Stakeholder Architecture Decision HTML Pattern

Use this pattern when source-backed technical architecture must become a standalone HTML artifact for asynchronous stakeholder alignment, review, or approval planning.

## Why this pattern exists

A technically correct architecture page can still fail as a stakeholder artifact if it starts with components instead of the decision. Build the decision path first, then make diagrams and detail support it.

## Comprehension pivot after a failed explanation

When a reader reports that prose, examples, or ASCII diagrams are still difficult to understand, change the presentation model rather than adding more text. Build a guided visual journey around one concrete actor or object moving through the system:

1. introduce each actor with a color-coded responsibility card;
2. place commonly confused subsystems on visibly separate branches;
3. reveal the workflow one step at a time, with the active actor, message, physical action, and human decision clearly distinguished;
4. introduce protocol or implementation detail only after the physical and product story is understood;
5. keep evidence status and open questions attached to the relevant visual element instead of collecting caveats in a distant appendix;
6. use interaction only when it improves orientation, comparison, or progressive disclosure.

**Completion check:** a reader can identify who acts, what physically moves or changes, what the software message means, what an acknowledgement does and does not prove, and which human or authority remains responsible. If those answers are still unclear, the artifact has not passed comprehension validation.

## Required artifact spine

1. **Purpose and stakes**: explain why the architecture change matters now.
2. **Architecture direction**: state the product or program commitment in direct language.
3. **Legacy approach versus improvement**: compare:
   - legacy/current operating shape;
   - committed architecture improvement;
   - stakeholder or product outcome.
4. **System architecture**: show boundaries and the consequential control path.
5. **Mandatory workflow**: diagram the safety, authorization, acknowledgement, or recovery sequence that cannot be bypassed.
6. **Architecture improvements**: group changes by product/system responsibility, not by file or library.
7. **Design commitments**: summarize governing rules without exposing internal alignment history.
8. **Delivery sequence**: order the work by dependency and outcome. Do not invent dates, effort, or owners.
9. **Definition of Done**: state the controls and capabilities that make the architecture complete.

Then evaluate the skill's four conditional content needs and ensure each applicable concern appears once without exposing internal template terminology:

- an **architecture-change comparison** for migrations, replacements, redesigns, remediations, and operating-model changes. When the required spine already contains **Legacy approach versus improvement**, strengthen that section rather than adding a duplicate. Use audience-facing labels such as `What changed`, `Previous condition`, `Implemented architecture`, or `Practical impact`, while preserving comparable dimensions and evidence status;
- **Security Architecture** when trust, identity, authorization, secrets, data protection, audit, exposure, abuse resistance, or recovery affects the decision;
- **Regulatory Compliance** when sourced regulatory, clinical, legal, quality-system, privacy, safety, or traceability obligations affect the decision;
- a **validation-status boundary** when proposed, simulated, locally verified, partial, or pre-release behavior could be mistaken for production readiness or external acceptance.

Keep Security Architecture and Regulatory Compliance separate. Put validation status in the smallest audience-appropriate location: claim-local wording, next-stage content, one concise status section, or a neutral project footer. Do not force a separate disclaimer section, do not use `reference-style` or reference-provenance language in the audience artifact, and do not claim a footer match without direct reference or approved-screenshot comparison. Preserve claim-local status throughout the body.

Keep source lists, evidence-status mechanics, mock/local test commentary, internal questions, and research history out of the stakeholder-facing surface. If the explicit purpose is approval or policy selection, include only the exact decisions owned by that audience.

## Claim-register rules for architecture artifacts

Register every current-state statement, target-state control, consequence, recommendation, diagram label, decision count, phase exit, and approval statement.

Use wording that keeps lifecycle state and evidence independent:

- “Current source includes upload primitives” is not “case-complete upload is implemented.”
- “Working decisions were aligned internally” is not client, quality, or regulatory approval.
- “Target architecture” is not deployed, validated, secure, compliant, or production-ready.
- A traceability map is intent until implementation, test evidence, and the appropriate review exist.
- Keep an unnamed architecture authority `Unknown`; a named quality owner for SRS/DHF review does not automatically own architecture approval.

## Business identity and technical terminology

Use the business product, capability, or decision as the artifact identity. Do not inherit the title from a source branch, implementation codename, internal subsystem, or reference artifact merely because the evidence originated there.

Before drafting, classify each important name:

- business/product identity for the artifact title, filename, hero, navigation, metadata, footer, registry, and handoff package;
- technical component for real interfaces, contracts, command surfaces, and subsystem boundaries;
- historical stage for migrations, replacements, and regression comparisons;
- reference provenance for internal calibration only.

A business-level architecture artifact can and should retain a component name inside technically meaningful sentences and diagrams. Do not solve naming feedback with a global search-and-replace.

## Heading scale and content fit

Measure the approved reference's computed desktop and mobile heading sizes. Do not make headings larger merely to make the page feel designed. If the new title is longer than the reference title, reduce the size until it has similar visual weight.

For long-form HTML without a stricter reference, cap a long desktop hero at `48px`, desktop section headings at `36px`, mobile hero headings at `36px`, and mobile section headings at `26px`. Treat these as maximums. Inspect real pixels for proportion, wrapping, crowding, clipping, and overlap.

## Grammar and copy verification

Once visible copy is stable, extract all recipient-facing text and run LanguageTool or an equivalent AI-assisted grammar checker. Review titles, navigation, labels, tables, diagrams, captions, notices, and footers, not only paragraphs. Resolve agreement, tense, number, punctuation, parallel structure, fragments, and awkward technical phrasing manually. Preserve product names, domain terms, measurements, evidence status, and approval authority when generic spelling suggestions are wrong.

Any material reviewer edit reopens naming, grammar, rendering, screenshot, and checksum verification.

## Diagram conventions

- Use direct architecture language. Add lifecycle labels only when the audience needs them to interpret the commitment correctly.
- Separate local runtime, cloud platform, and infrastructure boundaries.
- Put the consequential control on the diagram, such as “no sync during active case,” rather than leaving it only in prose.
- For mandatory flows, draw alternatives as branches from the decision point. Do not connect outcome boxes horizontally if that could imply sequencing.
- State the plain-language consequence directly in the heading, lead sentence, caption, or outcome column. Do not add “What this means for stakeholders” callouts.
- Use inline SVG and accessible `<title>` / `<desc>` nodes.

## Mobile diagram pattern

Wide architecture diagrams should remain readable rather than being compressed to illegibility:

```html
<div class="scroll-hint">Swipe or scroll diagram horizontally →</div>
<div class="diagram-card">
  <svg viewBox="0 0 1120 650" role="img" aria-labelledby="diagram-title diagram-desc">
    ...
  </svg>
</div>
```

```css
.diagram-card { overflow-x: auto; }
.diagram-card svg { min-width: 880px; }
.scroll-hint { display: none; }
@media (max-width: 680px) {
  .scroll-hint { display: block; }
}
```

The diagram scroller must not create page-wide horizontal overflow.

## Verification loop

1. Run the stakeholder artifact validator.
2. Parse the HTML for duplicate IDs, missing anchors, and external assets.
3. Open it in a browser and confirm zero console/JavaScript errors.
4. Inspect desktop pixels for hierarchy, overflow, contrast, and SVG arrow geometry.
5. Inspect a real mobile viewport at the hero, a diagram section, and the final Definition of Done section.
6. For scripted section captures, disable smooth scrolling before calling `scrollIntoView()` so the screenshot records the intended section:

```js
document.documentElement.style.scrollBehavior = "auto";
document.getElementById("section-id").scrollIntoView({ block: "start" });
```

7. Re-run validation after the final visual fix.

## Pitfalls

- Do not reuse an earlier architecture visual unchanged when the new audience job is decision-making. Rebuild the narrative around the decision spine.
- Do not lead with an impressive diagram and bury the requested action later.
- Do not copy an internal policy-question register, source list, mock-test caveat bank, or research narrative into a general stakeholder overview. Surface only decisions the named audience is expected to make.
- Do not use “What this means for stakeholders” labels. Write the consequence directly.
- Do not let a footer disclaimer repair unsupported claims; keep internal claim control rigorous before drafting the audience surface.
- Do not call internal alignment “locked” or “approved” unless the source and authority support that exact status.
- Do not stop at a full-page desktop screenshot. Mobile section captures catch stacked-table, long-heading, and wide-diagram failures that desktop review misses.
