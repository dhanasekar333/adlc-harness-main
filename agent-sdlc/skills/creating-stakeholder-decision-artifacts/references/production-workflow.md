# Stakeholder Artifact Production Workflow

> **Prerequisite:** Load this workflow only after `SKILL.md`'s framing completion criterion passes.

## 1. Bound every consequential claim

Before drafting headlines, metrics, diagrams, comparisons, risks, readiness, consequences, options, recommendations, or completion statements, use `templates/claim-register.md` and **REQUIRED REFERENCE:** `references/evidence-and-claim-status.md`.

Keep the evidence boundary claim-local: wording at the point of use must match the register. Preserve supplied counts and meaning exactly. A test result says only what its source states: `42 scenarios passed` is not proof of correctness, completeness, quality, coverage, operating conditions, or readiness. `Unknown` stays blank rather than plausible. A conventional role is not a source. Authority governs action, not truth; unsupported copy remains blocked even when an authority requests or approves it.

**Complete when:** every consequential claim has evidence status, source, current/target state, required gate, owner when relevant, and approved visible wording.

## 2. Build the decision spine

Write this six-part spine before adding technical depth:

1. purpose or opportunity;
2. stakes for this audience;
3. decision or understanding required;
4. strongest supported evidence;
5. unresolved risk, conflict, or validation boundary;
6. next action, owner, or gate.

Select only useful modules from `references/narrative-modules.md`. For substantial artifacts, use `templates/narrative-outline.md`. Evaluate **Before and After**, **Security Architecture**, **Regulatory Compliance**, and **Pre-Production Disclaimer** explicitly; include each applicable section exactly once, and record `No` or `Unknown` rather than silently skipping the applicability decision.

Load **REQUIRED REFERENCE:** `references/human-judgment-and-reference-closure.md` for substantial artifacts. Record the governing principles, meaningful rejected alternatives, mechanism-to-consequence bridges, deliberate visual emphasis, and closure treatment before production. When change is proposed, the Before and After section must show comparable dimensions in a table or equivalent visual structure: `current condition → proposed improvement → stakeholder consequence → evidence status / required proof`. For healthcare or safety-sensitive work, preserve the assurance chain from design principle through approval authority.

**Complete when:** an executive reader can act from the spine without opening an appendix, and the planned artifact passes the human-authorship gate rather than merely containing the expected section names.

## 3. Translate and route

For mixed or non-technical audiences, load **REQUIRED REFERENCE:** `references/audience-translation-patterns.md`. Put consequences before mechanisms and keep technical depth reachable through progressive disclosure.

Honor an explicit medium. Otherwise load **REQUIRED REFERENCE:** `references/medium-routing.md` and choose from the audience's job, not audience composition. If the audience job is `Unknown`, return to the framing gate. Invoke the production skill listed in the routing reference only after the route is established.

**Complete when:** the medium fits the audience's job and every specialist section has a plain-language consequence bridge.

## 4. Produce and gate

Default to one audience artifact with:

1. the decision or architecture commitment;
2. the plain-language product narrative;
3. consequential controls, outcomes, and delivery sequence;
4. optional technical depth and a Definition of Done.

Keep sources, search/research history, claim status, internal evidence boundaries, open-question registers, the claim register, and the review checklist internal. Surface an unresolved item only when the artifact explicitly asks that audience to decide it; otherwise convert it into an owned dependency, policy control, or delivery gate without question-form copy.

Do not use “What this means for stakeholders” framing. Write the consequence directly into the section heading, lead sentence, caption, or outcome column.

For substantial artifacts, choose the smallest audience-facing closure that preserves evidence integrity. A concise `Current validation status`, next-stage block, or neutral footer may be enough; use a separate final status section only when omission could materially imply integration, production, or external acceptance.

Use the actual reference footer for comparison only when it or an approved screenshot is accessible. Otherwise do not claim that the artifact follows, matches, or reproduces the reference. Keep calibration provenance internal and use project-specific audience language.

Before styling or rendering, apply the SKILL.md **Business naming, heading scale, and grammar gates**:

1. Create a noun map that separates the business/product identity, real technical components, historical stages, and internal reference provenance.
2. Use the business/product identity consistently in the title, filename, hero, navigation, metadata, footer, registry, and handoff package. Preserve technical names only where they identify a real interface, contract, subsystem, or comparison stage.
3. Measure any approved reference's rendered heading sizes. Do not exceed them by default, and reduce the scale when the artifact's heading is longer. For long-form HTML without a stricter reference, cap the long desktop hero at `48px`, desktop section headings at `36px`, mobile hero headings at `36px`, and mobile section headings at `26px`.
4. After copy is stable, run an AI-assisted grammar checker across all visible text and manually review agreement, tense, number, punctuation, parallel structure, sentence fragments, and awkward technical phrasing. Preserve domain names and evidence-bound wording.
5. Treat reviewer edits as new copy: rerun naming, grammar, desktop/mobile rendering, and checksum acceptance checks after every material visible-text change.

Before final verification, load **REQUIRED REFERENCE:** `references/anti-slop-authorship-gate.md`. Run detect mode across every visible surface, including titles, headings, cards, tables, diagram labels, captions, controls, status copy, and footer text. Fix decision slop before language slop, then fix visual slop: stronger prose cannot rescue a generic decision story, and a polished card grid cannot rescue weak hierarchy. Preserve protected meaning and update the source model or claim register before changing consequential facts, terminology, status, or authority.

Run the matching production skill's verification, then apply `templates/acceptance-review.md` internally.

For standalone HTML, also run:

```bash
python3 scripts/validate-artifact.py /absolute/path/to/artifact.html
```

**Complete when:** no critical failure remains, every applicable acceptance check passes, and each remaining limitation is visible where it changes interpretation. Decision-critical placeholders block external delivery.

## 5. Reconcile late or asynchronous reviews

A reviewer result arriving after the artifact first passes QA does not automatically invalidate the artifact, and agreement from reviewers is not implementation validation. Treat each review item as a proposal against the canonical evidence model.

1. Compare every reviewer recommendation with the claim register, approved decisions, source model, and current artifact.
2. Classify each item as `already covered`, `material refinement`, `conflict`, `out of scope`, or `requires authority/evidence`.
3. Resolve conflicts before editing. Do not silently average competing recommendations.
4. For a material refinement, update the canonical source model or claim register first, then the narrative, generated views, QA report, discoverability records, and checksum/provenance manifest as applicable. Never patch only the rendered artifact.
5. Re-run affected structural, decision-coverage, link, accessibility, visual, and checksum checks. Reuse prior visual evidence only when the rendered pixels and layout are unchanged; otherwise regenerate it.
6. Record that the review was reconciled and state what remains a policy, environment, implementation, or external-acceptance gate.

**Complete when:** every review item has a disposition, material refinements are consistent across all artifact representations, no approved decision regressed, and refreshed verification proves the final canonical package rather than the pre-review version.

## Calibration fixture

Load `references/reference-fixture.md` only when calibrating narrative or visual quality. It supplies reusable observations, not project facts, mandatory sections, or brand tokens.
