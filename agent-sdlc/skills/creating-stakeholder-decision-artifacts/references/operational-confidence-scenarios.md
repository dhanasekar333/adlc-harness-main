# Operational Confidence Scenarios

Use this pattern when a stakeholder understands the architecture diagram but still asks how the design improves real operations or why a module was added.

## Core correction

A component description is not an improvement explanation. Translate every consequential architecture element or improvement through:

```text
Current limitation
→ architecture control or module
→ concrete operating scenario
→ operational impact
→ visible confidence signal
```

A stakeholder should learn not only what the module does, but which failure it prevents, how it behaves during a normal or adverse day, and what observable evidence shows it worked.

## Two-direction operating loop

For platforms connecting an administrative application and a field/device application, show both directions separately:

1. **Administration to operation:** authorized user manages data in the Web App → cloud validates and versions it → assigned device receives it at a safe window → the active workflow pins the accepted version.
2. **Operation to administration:** local workflow completes its safety gates → evidence is sealed locally → durable outbox transfers it → cloud acknowledges durable storage → authorized Web App users see receipt/status.

Do not let a device-to-cloud upload diagram stand in for the administration-to-device story.

## Scenario set

Prefer one named-but-explicitly-illustrative day-in-the-life scenario spanning preparation, active operation, completion, and support visibility. Add adverse variants when consequential:

- normal first-attempt success;
- network unavailable, with local continuity and restart-safe retry;
- validation rejection, with retained evidence and controlled support recovery;
- device replacement/revocation when identity is material.

Keep examples inside locked architecture behavior. If a scenario touches unresolved policy, call it policy-controlled rather than inventing a value or authority.

## Architecture element card

For each module, include:

- **Purpose:** the operational failure or risk it prevents.
- **Example:** one actor, action, and system response.
- **Impact:** the facility, operator, support, safety, or reliability outcome.
- **Visible proof:** status, version, receipt, audit event, gate result, checksum, or authorization outcome visible to the appropriate actor.

Good visible proof is concrete but need not invent IDs or claim implementation. Examples: `Published v42`, `Installed v42`, `deferred: active case`, matching facility/device assignment, accepted receipt, unchanged retry checksum, structured rejection.

## Improvement card

An improvement section should use the same pattern, beginning with **Why added**. Avoid definition-only cards such as “Outbox: retries uploads.” Prefer:

> **Why added:** network failures must not lose evidence or block the next operation.  
> **Example:** connectivity is unavailable after completion, so the sealed package survives restart and waits locally.  
> **Impact:** operation continues while evidence remains recoverable.  
> **Confidence:** pending count, retry history, last error, and unchanged checksum are visible.

## Confidence review

Before delivery, ask whether a stakeholder can answer:

1. Who manages the data or policy?
2. How does it reach the correct operational system?
3. Which state or safety gate controls when it may apply?
4. What happens during network or validation failure?
5. How does completed evidence return to administrators?
6. Why does each major module exist?
7. What can an authorized user observe to confirm success or diagnose failure?

If any answer requires reading source code or inferring from a generic component box, the artifact has not passed operational-confidence review.

## Presentation and verification

- Use a short actor/responsibility view, a two-direction journey diagram, and a compact day timeline before dense module detail.
- Keep examples visibly illustrative and preserve target/current-state wording at the artifact level.
- For responsive `div`-based tables with `role="table"` and `role="row"`, add required `columnheader`, `rowheader`, and `cell` roles, or omit table ARIA roles entirely. Run an accessibility audit after visual verification.
- Wide SVGs may scroll inside their card on mobile, but the page itself must not overflow horizontally.
