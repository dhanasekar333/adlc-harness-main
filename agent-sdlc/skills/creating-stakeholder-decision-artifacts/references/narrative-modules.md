# Narrative Modules

Select modules because they help the audience decide or understand. Do not include every module by default.

| Module | Use when | Required content | Misuse guard |
|---|---|---|---|
| Executive metrics | A few sourced counts make scope or evidence legible | Metric, label, source/status | Never invent a readiness score. Do not mix observed and designed numbers without claim-local labels. |
| Purpose and stakes | Every artifact | Problem, affected stakeholder, consequence, decision | Avoid generic mission language. |
| Problem and consequence | Change needs justification | Observed issue, evidence, operational consequence | Phrase possible exposure as exposure, not as an incident that occurred. |
| Current versus target | A proposal or migration is discussed | Current fact, proposed target, gap, proof needed | Never use target-state tense for current behavior. |
| Analogy or domain model | A concept needs memorability | Mapping, limit of analogy, return to evidence | An analogy explains; it never proves. |
| Governing principles | Decisions need a common rationale | Ranked principles and trade-offs | Do not invent principles after decisions merely to decorate them. |
| Mandatory path | Safety, authorization, audit, or workflow sequence matters | Ordered path, gates, failure/recovery behavior | Show whether the path is observed, implemented, or proposed. |
| Decision card | Alternatives were evaluated | Choice, rejected alternatives, rationale, evidence, owner/status | Do not fabricate rejected alternatives. |
| Security Architecture | Identity, authorization, secrets, trust boundaries, data protection, auditability, network exposure, abuse resistance, or recovery materially affects the decision | Threat/trust boundary, architecture controls, mitigated failure, residual risk, evidence level, independent assurance gate | Control design is not penetration-test evidence, certification, or proof of effectiveness. |
| Regulatory Compliance | Regulatory, clinical, legal, quality-system, privacy, safety, or formal traceability obligations materially affect the decision | Applicable sourced obligation, mapped control, current evidence, unresolved gap, authority, validation/approval gate | Mapping and design intent are not regulatory approval or compliance certification. Do not invent applicability. |
| Architecture-change comparison | A migration, redesign, replacement, remediation, architecture improvement, workflow change, or operating-model change needs fast comparison | Comparable current/legacy condition, proposed future condition, practical impact, evidence status or required proof for both sides, presented in a table or equivalent scannable structure | Use audience-facing labels. Avoid unequal dimensions, speculative rows, target-state tense for current behavior, and internal template headings that weaken the document. |
| Validation-status boundary | Proposed, simulated, locally verified, partial, or pre-release behavior could be mistaken for production readiness or external acceptance | Established scope, next relevant validation stage, and only material unverified environments or authorities | Use claim-local wording, next-stage content, a concise status section, or a neutral footer. Do not force disclaimer boilerplate or reference-branded closure. It cannot repair body overclaims. |
| Requirements discovered | Investigation produced new requirements | Requirement, source, status, owner | Discovery is not approval or implementation. |
| Roadmap | Sequencing is a decision | Phases, exit evidence, decision gates | Do not invent dates or effort. |
| Definition of Done | Completion could be ambiguous | Observable exit conditions and validation authority | Separate implementation, verification, acceptance, and external approval. |
| Assurance notice | Interpretation needs a boundary | What is established, what is not, who validates next | A notice cannot repair misleading body copy. |

## Executive-path rule

Complete this sequence before adding technical depth:

1. What problem or opportunity is this about?
2. Why does it matter to this audience?
3. What decision or understanding is needed?
4. What is the strongest supported evidence?
5. What remains unresolved or externally validated?
6. What happens next?

The executive path must stand alone. Appendices deepen it; they do not contain the first clear statement of the decision.
