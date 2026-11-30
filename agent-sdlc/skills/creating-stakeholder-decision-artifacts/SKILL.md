---
name: creating-stakeholder-decision-artifacts
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Use when sourced technical or product material must become a stakeholder-facing artifact that enables a decision, alignment, review, or action."
---

# Creating Stakeholder Decision Artifacts

Build an evidence-bound decision story. **Frame before production.**

## Human-authorship gate

AI may perform the research, synthesis, writing, diagramming, and rendering. The artifact must still expose deliberate human judgment through priorities, trade-offs, rejected alternatives, consequences, evidence boundaries, and responsibility. It must not read like an equal-weight summary assembled from a generic card template.

For every substantial artifact, and whenever the user says the result looks AI-generated or insufficiently human, load **REQUIRED REFERENCE:** `references/human-judgment-and-reference-closure.md`. Apply its human-authorship review, architecture-change comparison guidance, healthcare assurance chain where applicable, and reference-informed closure calibration. Keep the calibration source internal unless the audience explicitly needs provenance.

**Completion criterion:** the artifact makes its point of view, governing principles, decision rationale, stakeholder consequences, evidence boundary, and deliberate visual emphasis identifiable from concrete sections; generic or inferred answers fail the gate.

## Anti-slop authorship gate

For every substantial stakeholder artifact, and whenever a reviewer says the result looks AI-generated, generic, templated, polished-but-empty, or visually repetitive, load **REQUIRED REFERENCE:** `references/anti-slop-authorship-gate.md`.

Use its human-owned `25/50/25` loop: human intent first, AI production in the middle, and human judgment at the end. Run the gate only after the claim register and decision spine are stable. Review three separate failure classes:

1. **Decision slop:** no defensible point of view, priority, trade-off, consequence, evidence boundary, owner, or enabled action.
2. **Language slop:** interchangeable AI formulas, inflated importance, vague abstractions, unsupported attribution, robotic rhythm, or fake-profound closure.
3. **Visual slop:** equal-weight card grids, decorative metrics/icons/motion, repetitive layouts, weak reading order, or polish that hides evidence and status boundaries.

Detection precedes editing. Name and quote each language finding, identify the affected visual structure, then make the smallest evidence-preserving correction. Do not silently rewrite source quotations, approved requirements, protocol/domain terms, measurements, status classifications, security/clinical/regulatory language, owners, or approval authorities. If protected meaning must change, update the source model or claim register first.

**Completion criterion:** a reviewer can identify the project-specific decision, governing principles, selected and rejected trade-offs, mechanism-to-consequence chain, evidence/status boundary, deliberate visual emphasis, and next owner/action. Removing suspicious phrases without fixing generic reasoning or hierarchy fails the gate.

## Annotation-review gate

For every substantial artifact, decide whether precise human annotation would improve review, approval, or revision. When the output is HTML or can reasonably use an HTML review surface and annotation adds value, load **REQUIRED WORKFLOW:** `lavish` and combine it with this skill:

1. Complete the evidence-bound stakeholder narrative and real-browser verification first.
2. Open the verified HTML through Lavish for element, text-range, diagram, and structured-decision feedback.
3. Apply the returned feedback without weakening claim boundaries or changing approval authority.
4. Repeat until the human ends the review, then run final browser/PDF/export verification and deliver the clean artifact.

Use this combination for decision packs, architecture reviews, comparisons, PRDs, implementation approaches, approval gates, and other review-heavy artifacts. Skip Lavish when the artifact is too small, non-visual, final-only, or annotation would not improve the outcome. Keep client-sensitive sessions local; never use `lavish-axi share` without explicit approval.

## Frame the artifact

Record:

- sources and precise locations;
- audience, technical depth, and audience job;
- decision, alignment, review, or action enabled;
- decision and validation authorities when applicable;
- requested medium, sharing context, branding, and confidentiality constraints.

Requests to “make it polished,” “make it impressive,” or “build confidence” describe presentation intent, not the enabled outcome. Infer defaults only when they assign no intent, evidence, or authority. Use `templates/artifact-brief.md` for complex intake.

**Outcome-type fidelity:** Do not force an approval or decision request into an artifact whose actual job is explanation, understanding, alignment, or status communication. The skill name is not permission to invent an ask. If the approved reference and source brief begin with the problem, explain the change, and close with evidence or delivery status, preserve that shape. An internal workflow gate, such as confirmation before PRD creation, stays internal unless the user explicitly makes it the recipient-facing purpose. For explanation-first architecture artifacts, use `Problem → Why It Matters → Current/Previous State → Improved/Proposed State → What Changed`, then supporting evidence and validation status. Do not add a “Decision Requested” hero, first section, or closing call to action without source or user authority.

**Completion criterion:** sources, audience/job, enabled outcome, and applicable authorities are identified; delivery constraints are recorded or explicitly open.

## Framing gate

When the criterion fails, produce only the exact field set from `templates/artifact-brief.md` as an internal intake brief:

- copy known values from the supplied material without expanding counts or meaning;
- write literal `Unknown` for missing values;
- ask only for missing field names that change the enabled outcome, evidence boundary, authority, confidentiality/branding, or medium.

The intake brief contains no decision spine, audience-artifact outline, examples, candidate decisions, replacement copy, options, roadmap, recommendation, hypothetical content, or production-skill routing. Internal status is not a truth waiver. Stop after the brief.

When the criterion passes, load **REQUIRED WORKFLOW:** `references/production-workflow.md`. Load it only after the framing gate passes.

## Problem-first change constitution

When an artifact explains an architecture, product, workflow, operating-model, or remediation change, establish the problem before implementation results, metrics, completion status, or solution detail.

Use this primary story order unless the audience has already approved a different decision spine:

1. Define the business capability and the exact scope.
2. State the previous problem with concrete, source-supported conditions.
3. Explain why the problem mattered through change, review, operation, risk, or decision consequences.
4. Show the previous state.
5. Show the improved or proposed state.
6. Compare what changed on the same consequential dimensions.
7. Present implementation evidence, metrics, status, and remaining gates.

Apply a constitutional purpose test to every visible element. A title, sentence, navigation label, metric, diagram, control, or visual treatment must help the reader understand the capability, problem, consequence, state comparison, decision, evidence, or required action. If it serves none of those purposes, remove it. Do not retain wording merely because it sounds polished, technical, or impressive.

For architecture-change artifacts, the previous-state and improved-state diagrams must use comparable boundaries, labels, scale, and dimensions. A simple legacy sketch followed by an unrelated detailed target diagram fails the comparison gate. Keep external interfaces visibly stable when that is part of the claim, and distinguish business capabilities from technical adapters and workflow stages. Attribute each problem to the exact architecture boundary that owns it. When an adjacent team-built or client-owned interface remained stable, present it as a preserved capability and never let comparison copy imply that it caused an internal responsibility problem.

Do not lead the hero with module counts, test counts, coverage, method or line counts, generic completion status, or internal terms when the reader still does not know what the capability is, what was wrong, or why the change mattered. Evidence remains essential, but it follows the core change story.

When reviewer feedback changes the narrative authority, identity, scope, comparison model, or display controls, update the internal artifact design, claim register, implementation plan, registry, and acceptance model before editing the rendered file. A polished HTML, PDF, or deck that conflicts with its source model is not complete.

**Completion criterion:** a reader can explain the capability, previous problem, consequence, previous state, improved state, and evidence boundary without starting from implementation metrics or internal delivery history.

## Stakeholder-facing surface rule

Keep research machinery internal. The audience artifact speaks as the product or program, not as the analyst who assembled it.

By default, do **not** expose:

- research questions, source/resource lists, search history, or claim-register mechanics;
- internal mock/local evidence commentary or repeated proof-status disclaimers;
- headings such as “What this means for stakeholders” that talk about the audience from the outside;
- unresolved questions unless the artifact's explicit job is to obtain that stakeholder's decision.

**Client-surface verification-language guardrail:** Keep exact host, operating-system, fixture, mock, simulator, local-evidence, branch, commit SHA, fixed-point, and internal provenance labels in the internal claim register and acceptance record. State scope as a positive capability or architecture focus, not as a disclaimer about what “this artifact” covers or does not represent. Present later work as a delivery path or next stage, not as a list of exclusions, missing proof, or separate gates. Preserve any footer, legal, regulatory, attribution, or fixed disclaimer block that the user marks as exact; do not rewrite it during body-copy cleanup. Do not expose shorthand such as `Linux`, `local/mock`, `mock only`, `simulator proof`, branch names, commit hashes, or fixed-point identifiers on a client-facing surface unless that detail is materially relevant to the client's decision or the user explicitly requests it. Translate current proof into the verified behavior or result, name the next product-relevant validation stage, and assign real-device or external validation to the appropriate product/client authority. Never imply that Windows, target-system, hardware, device, production, or acceptance validation is complete when it is still planned. Do not place presenter instructions, reading-path explanations, or commentary about which sections are “technical depth” inside the client artifact; navigation and hierarchy must communicate that structure without narration. If positive wording would make the status misleading or leave ownership unclear, stop and ask the user for audience-approved wording before publishing.

Present supported architecture commitments, operating rules, outcomes, delivery sequence, and Definition of Done directly. Convert unresolved implementation details into owned dependencies or configurable policy controls, or keep them in the internal review material. This surface rule does not relax truth: claims still need internal source and status control.

## Business naming, heading scale, and grammar gates

Apply these gates to every recipient-facing artifact before production and again after reviewer-driven edits.

### Business naming gate

Name the artifact for the business product, capability, program, or decision it actually covers, not for the source branch, internal subsystem, reference artifact, implementation codename, or historical provenance that happened to supply the evidence.

Before drafting, classify important nouns as:

- **business/product identity**: the top-level artifact title, filename, navigation label, metadata, and footer identity;
- **technical component**: retained only where it names a real interface, contract, command surface, subsystem, or architecture boundary;
- **historical stage**: retained only where chronology, migration, replacement, or comparison would become ambiguous without it;
- **reference provenance**: internal unless the audience explicitly needs it.

Run a naming sweep across the title, filename, hero, navigation, diagrams, captions, tables, metadata, footer, registry, and handoff copies. Do not mechanically replace every technical term. The artifact may be about a business product while accurately naming an internal subsystem where that subsystem has architectural meaning.

**Completion criterion:** a stakeholder can tell what business product or decision the artifact concerns, while an engineer can still identify the real technical components and historical stages.

### Heading-scale gate

Do not use oversized headings as a shortcut to visual impact. When an approved reference exists, measure its rendered heading scale and do not exceed it without explicit approval. A longer title normally needs a smaller size than a short reference title.

For long-form desktop HTML, use these conservative defaults unless the approved reference or brand system requires smaller values:

- long hero heading: maximum `48px`;
- section heading: maximum `36px`;
- mobile hero heading: maximum `36px`;
- mobile section heading: `26px`.

These are caps, not targets. Reduce them when text wraps into an awkward block, dominates the viewport, weakens hierarchy, or crowds the next content. Verify the computed CSS size and inspect real desktop and mobile pixels. “No clipping” is necessary but insufficient; the heading must look proportionate to its content and the reference.

### Grammar and copy-integrity gate

Run an AI-assisted grammar review across **every visible text surface**, including title, navigation, hero, status labels, cards, tables, diagrams, captions, controls, notices, and footer. Check agreement, tense, number, articles, punctuation, parallel structure, modifier placement, sentence fragments, and awkward technical phrasing. Preserve approved claims, measurements, product names, domain terms, status boundaries, and authority language.

Treat every title and heading as a claim, not merely a label. Verify **semantic number** against the supported scope: use a singular noun for one change and a plural noun for multiple changes. For example, use `Architecture Improvement` only when the artifact presents one improvement; use `Architecture Improvements` when it presents several. Check noun and adjective forms, modifier attachment, and singular/plural agreement across the browser title, H1, navigation identity, filename, metadata, diagram titles, and footer. A sentence can be grammatically valid yet still be wrong for the artifact's meaning.

Use LanguageTool or an equivalent checker when available, but review every finding. Add product and domain names to the accepted vocabulary or classify their spelling findings as intentional; never change product names, company names, protocol terms, acronyms, or model names merely to make a generic checker green. Follow the automated pass with a human editorial read because zero tool findings does not prove clarity.

After any reviewer-driven naming, terminology, or content edit, rerun the naming sweep, grammar review, browser rendering, responsive checks, and artifact checksum/acceptance record. Partial rechecks are not sufficient when visible copy changed.

**Completion criterion:** no unresolved grammar finding remains, protected terminology is intact, awkward but technically grammatical phrases have been edited for clarity, and the acceptance record identifies the checker and the reviewed exceptions.

## Conditional assurance and comparison sections

Evaluate these four sections for every stakeholder artifact, but include each one only when the artifact's content and audience job make it consequential. Each applicable section must appear exactly once. Use a dedicated, clearly named section in substantial HTML, document, PDF, or deck artifacts; in compact media, preserve the same content under an equivalent visible heading rather than forcing boilerplate. If an existing section already fulfills the contract, rename or strengthen it instead of adding a duplicate.

| Section | Include when | Must establish | Misuse guard |
|---|---|---|---|
| **Architecture-change comparison** | A migration, redesign, replacement, remediation, or operating-model change is being proposed or reviewed | Comparable current/legacy condition, proposed future condition, practical impact, and evidence status for each side | Use audience-facing labels such as `What changed`, `Previous condition`, `Implemented architecture`, or `Practical impact`. Do not expose internal template terminology when it weakens the document. Do not compare unequal dimensions or present the target state as implemented. |
| **Security Architecture** | Identity, authorization, secrets, data protection, trust boundaries, auditability, network exposure, abuse resistance, or recovery materially affects the decision | Threat/trust boundary, architecture controls, prevented or mitigated failure, residual risk, evidence level, and independent assurance still required | Security design is not penetration-test evidence, certification, or proof of effectiveness. |
| **Regulatory Compliance** | The product or decision operates under regulatory, clinical, legal, quality-system, privacy, safety, or formal traceability obligations | Applicable obligation from supplied evidence, mapped architecture/process control, current evidence, unresolved gap, authority, and validation/approval gate | A mapping, design intent, or generated traceability matrix is not regulatory approval or compliance certification. If applicability is unknown, say so rather than inventing a regime. |
| **Validation-status boundary** | Proposed, simulated, locally verified, partially implemented, or otherwise pre-release behavior could be mistaken for production readiness or external acceptance | What is established, the next relevant validation stage, and only those unverified environments or authorities whose omission would materially mislead | Use concise project language and the smallest suitable location: claim-local wording, status section, next-stage section, or footer. Do not force a separate disclaimer section or reference-branded footer. It cannot repair body overclaims. |

When more than one applies, keep them distinct. Do not collapse **Security Architecture** and **Regulatory Compliance** into one vague assurance section: architecture controls, independent security assurance, compliance mapping, and authority approval are different claims and gates. Load `references/narrative-modules.md` for the reusable content contract.

## Engineering artifact to leadership artifact conversion

When an existing implementation artifact must be converted for a mixed audience such as client leadership plus delivery/company leadership, do not merely simplify its terminology or overwrite the technical original.

1. Preserve the implementation artifact as the engineering companion or annex.
2. Create a separate stakeholder decision story whose opening identifies the approval, governance alignment, or authorization requested.
3. Translate team activities into consequences: operational continuity, release confidence, supportability, data protection, accountability, rollback, and future changeability.
4. Replace file-, tool-, and team-first sections with this sequence:
   - decision requested;
   - why it matters now;
   - current limitation;
   - committed or proposed operating model;
   - normal and adverse operating scenarios;
   - business and operational outcomes;
   - authority and governance split;
   - dependency-ordered adoption path;
   - observable Definition of Done;
   - exact approval or next action requested.
5. Keep technical mechanisms reachable through progressive disclosure and link the engineering companion rather than reproducing its full implementation matrix.
6. Separate authorities explicitly. Client/product/quality authority, delivery-governance authority, implementation ownership, and validation authority are not interchangeable.
7. For joint client and delivery leadership, use one balanced narrative rather than two stitched summaries: client-facing consequences and delivery accountability should appear together for each major control.
8. Keep current findings, target controls, and external acceptance gates distinct. Do not imply hardware, production, regulatory, or client acceptance from source review or local verification.

The conversion is complete only when a leadership reader can state the requested decision, the risk being controlled, the operating outcome, who is accountable, what proof will be visible, and where to find implementation detail without reading the engineering artifact end to end.

## Operational-confidence gate

When stakeholders ask how architecture elements improve smooth operation, or why added modules should increase confidence, do not answer with more component definitions. For every consequential module or improvement, show:

```text
current limitation → architecture control → concrete operating scenario → operational impact → visible confidence signal
```

Show both directions when an administrative Web App and an operational/device application share a platform: administration-to-device data distribution and device-to-administration completed-evidence return. Include normal and consequential failure scenarios, keep examples inside supported target behavior, and attach proof such as versions, gate results, receipts, checksums, status, audit events, or authorization outcomes.

**Completion criterion:** a stakeholder can identify who acts, how data reaches the correct operational system, which state gate controls it, what happens during failure, why each major element exists, and what an authorized user can observe to confirm success or diagnose failure. Load `references/operational-confidence-scenarios.md` for the full reusable pattern.

## Class-level production patterns

- For transcript, meeting-note, automated-recap, or AI action-item audits, load `references/transcript-decision-audit.md`. It covers completeness checks, speaker mapping, sentence-level evidence, decision/proposal/action classification, conservative terminology normalization, and claim-by-claim recap verification.
- For a source-backed target architecture, migration direction, safety/control flow, or cloud/platform design that must become a standalone stakeholder HTML artifact, also load `references/stakeholder-architecture-decision-html-pattern.md`. It covers commitment-first structure, legacy/improvement/outcome comparison, mandatory-flow diagrams, mobile diagram treatment, and desktop/mobile verification.
- For an internal implementation-approach artifact that must be understood asynchronously across engineering teams, load `references/interactive-implementation-approach-artifacts.md`. Use a worked end-to-end example plus a change-scenario matrix or simulator to show exactly which boundaries, versions, controls, and owners change. Preserve the user-approved theme across every delivered representation: a dark or darker HTML artifact must also produce a dark PDF unless the user explicitly requests a light print variant. Treat print as a separate rendering target, add explicit print-color overrides, render representative PDF pages to images, and inspect them before delivery.
- Before delivering any standalone stakeholder HTML/PDF pair, load `references/html-pdf-verification-runbook.md`. It covers localhost browser review, console hygiene, desktop/mobile overflow, intentionally scrollable diagrams, interactive-state checks, PDF text assertions, all-page contact-sheet inspection, and evidence-boundary acceptance reporting.
- **Complete document navigation:** for long standalone stakeholder artifacts, enumerate every top-level `<section id="...">` after authoring. The “On this page” navigation must contain exactly one matching anchor for every top-level section, in rendered document order. Verify set equality, order equality, and at least one real browser click before delivery. Do not shorten the index into a selective summary.
- **Visual-comprehension correction:** when the user says prose, examples, or ASCII diagrams remain hard to understand, treat that feedback as a failed validation gate. Stop iterating on the same text format and switch to a concrete visual journey with color-coded responsibilities, progressive disclosure, inline SVG, and step controls where they improve comprehension. Keep commonly confused subsystems on visibly separate branches and preserve evidence boundaries inside the visual story. The architecture HTML reference contains the full pivot pattern and completion check.
