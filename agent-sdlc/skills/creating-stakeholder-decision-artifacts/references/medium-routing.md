# Medium Routing

An explicit user request wins. Otherwise route from the **audience's job**: live decision, asynchronous reading, formal review, or archive. Audience composition such as `executive`, `technical`, `mixed`, or `client` does not establish that job. When the job is unknown, keep the medium unknown and produce only an internal brief or outline.

| Audience job | Preferred medium | Required production skill | Verification |
|---|---|---|---|
| Read/share a long progressive explainer | Standalone HTML | `html-artifact`; add `diagramming-artifacts` when diagrams matter | Browser open, console, responsive/print check, validator |
| Make a decision in a live meeting | Deck or HTML presentation | `claude-design` or `html-ppt` | Slide count, readability, navigation/export, decision path |
| Formal review, attachment, print, or archive | Document/PDF | `document-production` | Text extraction, page layout, fonts, links, file integrity |
| Review rendered state asynchronously or on mobile | Screenshots plus source artifact | Matching production skill | Representative viewport coverage and legibility |
| Audit or internal approval | Evidence register/review checklist alongside audience artifact | This skill's templates | Claim coverage and approval owner |
| Explain one substantial architecture/workflow | HTML/SVG or editable diagram within the artifact | `diagramming-artifacts` | Labels, arrows, overflow, evidence status |

## Routing questions

Ask only when the answer changes delivery:

- Is this for live presentation, asynchronous reading, formal review, or archival use?
- Must recipients edit the output?
- Is offline/self-contained sharing required?
- Is PDF or print fidelity mandatory?
- Are brand tokens available?
- Does confidentiality restrict links, external assets, or publishing?

## Default output bundle

Deliver the requested audience artifact. Keep the claim register and acceptance review internal unless the user requests them, auditability matters, or a reviewer needs the evidence trail.

## Interaction posture

For HTML, default to sticky navigation, native progressive disclosure, purposeful SVG diagrams, and restrained motion. Interaction must improve comprehension or decision capture. Do not add motion merely to appear premium.

## Brand policy

Use supplied project/client tokens. Otherwise use the production skill's premium neutral default. Do not reuse the reference artifact's palette or layout automatically.
