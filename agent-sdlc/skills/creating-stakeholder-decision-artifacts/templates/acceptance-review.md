# Acceptance Review

## Pass rule

The artifact passes only when:

1. every critical-failure box is clear;
2. every applicable lane check is complete;
3. each `N/A` has a one-line rationale;
4. every remaining limitation is visible where it changes interpretation.

## Critical failures

Any checked item blocks delivery:

- [ ] Unsupported metric or source claim
- [ ] Proposal, inference, assumption, or assessment presented as implemented fact
- [ ] Test or simulation presented as target-environment, production, or client acceptance
- [ ] Compliance mapping presented as approval
- [ ] Security architecture presented as independent security assurance
- [ ] Body wording stronger than its claim register entry
- [ ] Unsourced confidence or trajectory wording such as `on track`, `standard`, `strong`, `solid`, `complete`, `ready`, `near`, `final`, or `approved`
- [ ] Authority approval used to upgrade evidence status or authorize unsupported factual wording
- [ ] “Publish anyway,” authority override, or disclaimer-qualified overclaim offered as an external-delivery option
- [ ] Supplied counts expanded into unsourced denominators, coverage, completeness, quality, or readiness claims
- [ ] Internal brief or outline fills an unknown decision-spine field with hypothetical concrete content
- [ ] A paraphrase adds unsourced purpose, quality, scope, totality, mechanism, or consequence
- [ ] Explicit user medium ignored
- [ ] Decision-critical placeholder left in external output

## Truth lane

- [ ] Every consequential audience claim, including generated consequences, options, and recommendations, appears in the claim register.
- [ ] Unknown decisions, dates, owners, environments, gates, mechanisms, and source locations remain explicitly unknown rather than plausible filler.
- [ ] A conventional role is not presented as a sourced owner or authority.
- [ ] Claim-local wording matches evidence status, state, and required gate.
- [ ] Sources and precise locations are preserved.
- [ ] Current and target states are distinguishable.
- [ ] Conflicts, authority decisions, and external validation remain visible.
- [ ] Metrics, risk labels, readiness, completion, confidence, and trajectory language have an identified basis.
- [ ] Counts stay scoped to the counted result and do not imply quality, completeness, operating conditions, or readiness.

## Comprehension lane

- [ ] The opening enables a specific human decision, understanding, review, or action rather than presenting a generic technical overview.
- [ ] The decision spine identifies purpose, stakes, decision, evidence, boundary, and next action.
- [ ] An executive reader can act without opening the appendix.
- [ ] Governing principles visibly drive later choices and trade-offs rather than decorating decisions after the fact.
- [ ] Meaningful rejected alternatives and their rationale are shown when alternatives were actually evaluated.
- [ ] Consequences precede mechanisms.
- [ ] Specialist terms are defined on first use or in a reachable glossary.
- [ ] Dense technical sections include a plain-language consequence bridge.
- [ ] Technical evidence remains reachable for reviewers.
- [ ] A proposed improvement includes exactly one scannable Before and After structure with comparable current condition, proposed improvement, stakeholder consequence, and evidence status or required proof.
- [ ] When confidence is an artifact objective, every consequential module or improvement includes a concrete scenario, operational impact, and visible confidence signal.
- [ ] When administration and operation are separate surfaces, the artifact shows both administration-to-operation data distribution and operation-to-administration evidence return.
- [ ] Consequential failure conditions such as offline operation, retry, duplicate, or validation rejection are explained without inventing policy or implementation status.
- [ ] Healthcare or safety-sensitive content preserves the chain from design principles through controls, mitigated failure, requirement traceability, verification evidence, and approval authority.

## Presentation lane

- [ ] The requested medium is honored, or the routed medium follows a known audience job.
- [ ] Audience composition is not used as a substitute for an unknown audience job or medium.
- [ ] The matching production skill's verification ran.
- [ ] Visual emphasis is selective and intentional; safety, risk, decisions, and next actions do not appear as interchangeable equal-weight cards.
- [ ] Primary navigation, hierarchy, tables, and diagrams are legible.
- [ ] Responsive, print, export, or sharing behavior fits the selected medium.
- [ ] Links and required assets resolve in the delivery context.
- [ ] Confidentiality and brand constraints are satisfied or visibly open before external delivery.
- [ ] When an evidence boundary is necessary, it uses concise audience-facing language and the smallest suitable placement rather than forced disclaimer boilerplate.
- [ ] The artifact title, filename, hero, navigation, metadata, footer, registry, and handoff copies use the actual business/product identity rather than an internal subsystem, source branch, codename, or reference artifact.
- [ ] Technical component names remain where they identify real interfaces, contracts, command surfaces, architecture boundaries, or historical comparison stages; terminology was not removed through blind global replacement.
- [ ] When an approved visual reference exists, rendered heading sizes were measured and the artifact does not exceed them without explicit approval.
- [ ] Long-form HTML headings are proportionate to their content. Without a stricter approved reference, the long desktop hero is no larger than `48px`, desktop section headings no larger than `36px`, mobile hero headings no larger than `36px`, and mobile section headings no larger than `26px`.
- [ ] Computed heading sizes and real desktop/mobile pixels were inspected; headings do not dominate the viewport, wrap awkwardly, clip, overlap, or crowd the following content.
- [ ] An AI-assisted grammar checker reviewed every visible text surface, and a human editorial pass resolved agreement, tense, number, punctuation, parallel structure, fragments, and awkward technical phrasing.
- [ ] Product names, company names, domain terms, acronyms, measurements, evidence boundaries, and approval authorities were preserved rather than rewritten to satisfy a generic grammar or spelling suggestion.
- [ ] Any material reviewer-driven copy edit triggered fresh naming, grammar, browser, responsive, screenshot, checksum, and acceptance-record verification.
- [ ] Reference-artifact provenance such as `reference-style` or `reference-inspired` is absent from the audience surface unless explicitly required.
- [ ] A reference-footer match is claimed only when the accessible reference or an approved screenshot was compared for structure, spacing, typography, color, placement, and desktop/mobile behavior.

## Remaining limitations

| Limitation | Interpretation or decision affected | Owner/gate | Visible location |
|---|---|---|---|
|  |  |  |  |
