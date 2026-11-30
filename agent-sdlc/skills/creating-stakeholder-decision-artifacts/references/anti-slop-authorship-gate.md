# Anti-Slop Authorship Gate

Use this after the claim register and decision spine are stable, before final rendering and delivery. The goal is not to conceal AI use or defeat AI detectors. The goal is to remove generic machine-shaped choices while preserving evidence, technical precision, and accountable human judgment.

## Human-owned 25/50/25 loop

Use Peter Yang's editing philosophy as the operating model:

1. **First 25%, human intent:** establish the audience job, decision, point of view, governing principles, evidence boundary, and meaningful trade-offs before AI production.
2. **Middle 50%, AI execution:** let AI synthesize, draft, structure, diagram, and render from the approved evidence and narrative.
3. **Final 25%, human judgment:** review every visible surface, restore precise voice and emphasis, challenge generic claims, approve consequential wording, and verify that the result still expresses the intended decision.

AI may do most of the production. It must not invent the intent at the beginning or approve its own judgment at the end.

## Three-layer review

### 1. Decision slop

Flag an artifact when it is polished but does not reveal why this material was selected or what the reader should decide. Require concrete answers:

- What decision, understanding, or action does the opening enable?
- Which principles drove the recommendation, in what priority order?
- Which meaningful alternatives were rejected, and why?
- Which failure or operating risk does each major control prevent or mitigate?
- What evidence supports the direction?
- What remains proposed, unverified, or outside the author's authority?
- Who owns the next action, validation, or approval?

A summary of all available material is not a decision story. Equal coverage is not neutrality when some risks and decisions matter more than others.

### 2. Language slop

Audit every visible sentence, including titles, section headings, cards, tables, metrics, diagram labels, captions, controls, status text, and footer copy. Detection comes before editing. Name the pattern, quote the copy, and propose the smallest evidence-preserving fix.

Common patterns and positive replacements:

- **Binary contrast:** `It is not X. It is Y.` State the supported priority directly.
- **Throat clearing:** `Here is the thing`, `Let us be clear`, `The uncomfortable truth`. Begin with the claim.
- **Faux insight:** `What most teams miss`, `The part nobody tells you`. Make the evidence-backed observation without flattering the author.
- **Importance puffery:** `pivotal moment`, `transformative shift`, `testament to`, `changes everything`. Name the concrete change and consequence.
- **Fake-strong abstraction:** `serves as a hub`, `enables seamless orchestration`, `drives efficiency`. Name the actor, mechanism, and observable outcome.
- **Superficial analysis:** trailing phrases such as `highlighting`, `showcasing`, or `underscoring` that claim meaning without explaining it. Replace them with the actual consequence or remove them.
- **Weasel attribution:** `experts agree`, `studies show`, `industry best practice`. Name the source and scope or remove the claim.
- **Synonym cycling:** changing a stable technical term merely for variety. Repeat the authoritative domain term.
- **Dramatic fragmentation:** stacked fragments, self-answered rhetorical questions, and mic-drop endings. Use a direct sentence, concrete takeaway, or next action.
- **Fake-profound closure:** a slogan or metaphor that overstates the evidence. End with the decision, required proof, owner, or next gate.
- **Robotic symmetry:** every paragraph, card, or section using the same sentence shape. Let the content determine rhythm and depth.
- **Unnecessary recap:** a final section that repeats the artifact. Close on the observable decision, status boundary, or action.

Do not ban a word merely because models overuse it. Technical terms such as `robust`, `agent`, `control`, `workflow`, or `architecture` remain when they are the most precise words. Replace vague uses, not valid domain language.

### 3. Visual slop

Flag visual choices that make the artifact feel generated rather than authored:

- every idea rendered as an equal card;
- repeated `headline + three cards` sections without information need;
- generic metrics, icons, gradients, glows, or motion used as decoration;
- safety, risk, evidence, decisions, and next actions given identical visual weight;
- diagrams that decorate component names but do not explain control flow, failure behavior, or responsibility;
- dense collections of badges, pills, and status labels without a reading order;
- visual polish that hides current-versus-target status.

Replace decoration with editorial hierarchy. Give the central decision, consequential risk, selected trade-off, evidence boundary, and next action deliberate prominence. Use cards, diagrams, metrics, or motion only when each one has a specific information job.

## Protected meaning

An anti-slop pass is downstream of evidence and domain authority. It must not silently alter:

- source quotations;
- approved requirements or acceptance criteria;
- protocol names, command names, identifiers, units, or domain terminology;
- security, clinical, regulatory, legal, or compliance language whose exact wording matters;
- test counts, measurements, dates, status classifications, owners, or approval authorities;
- the distinction between designed, implemented, locally verified, deployed, externally validated, and accepted.

When clearer wording would change protected meaning, update the source model or claim register first and obtain the required authority. Do not patch only the rendered artifact.

## Pass procedure

1. Confirm the claim register and decision spine are current.
2. Run **detect mode** across all visible copy and the visual structure.
3. Classify each finding as decision, language, or visual slop.
4. Apply the smallest correction that improves specificity without weakening voice, evidence, or domain precision.
5. Read the complete artifact as one story. Remove repeated conclusions and restore deliberate emphasis.
6. Require human review of consequential claims, recommendations, rejected alternatives, status boundaries, and closure.
7. Re-run claim, accessibility, responsive, rendering, and export verification after material changes.

## Completion test

The gate passes only when a reviewer can identify, from the artifact itself:

- the decision or understanding enabled;
- the author's governing principles and selected trade-offs;
- the mechanism and its concrete consequence;
- the evidence supporting each consequential claim;
- the distinction between current fact, target design, remaining proof, and approval authority;
- the deliberately emphasized risk, decision, and next action;
- language that sounds specific to this project and audience rather than interchangeable with another polished AI artifact.

If only the suspicious phrases were removed but the reasoning, hierarchy, and accountability remain generic, the artifact is still slop.

## Provenance

This gate adapts the human-first editing philosophy and named anti-slop pattern approach from Peter Yang's MIT-licensed `no-ai-slop` skill, inspected at commit `61c21c351da4dcb40946a11fead978f2078a2c65`:

- https://github.com/petergyang/no-ai-slop
- https://x.com/petergyang/status/2079943830024188105

The stakeholder-specific decision, evidence, protected-meaning, and visual-authorship rules are local adaptations for this skill package.
