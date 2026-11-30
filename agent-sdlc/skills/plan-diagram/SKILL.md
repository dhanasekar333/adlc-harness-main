---
name: plan-diagram
description: "[v1 legacy, only for /jira-story-executor and /story-executor; the v2 pipeline uses /sdlc] Mermaid diagrams (Sequence, Component, Journey) in plan comments. Grounded in real artifacts only."
user-invocable: false
disable-model-invocation: false
---

Generates up to 3 Mermaid diagrams to accompany an implementation plan comment on a GitHub issue. Each diagram must be grounded in real, named artifacts — no placeholders, no invented nodes.

**Invoked by:** `claude-feature-development-test.yml` during the `create-feature-plan` job

---

## When to use this skill

Only when called from the `create-feature-plan` workflow step. Do not invoke speculatively or outside the plan comment context. The diagrams are appended to the plan comment immediately after the implementation plan body.

---

## STRICT CONFIDENCE RULE

- Only generate a diagram if you have enough information from the issue to make it accurate and specific.
- Every node must map to a real file path, real API endpoint, real DB column/table, or real user action explicitly stated or clearly implied by the issue body, `traceability_matrix`, `api_contract.yaml`, `db_schema.sql`, or the existing codebase.
- Do NOT generate placeholder or vague diagrams with generic names like `Component A → Component B` or `Service → Database`.
- If you cannot confidently populate a diagram with real names, skip that diagram entirely.
- If you cannot confidently generate any of the 3 diagrams, omit the diagram section from the comment entirely — do not post an empty or partial section.
- Each diagram must cite at least one specific file path, column name, API route, or acceptance criterion from the issue.

---

## Diagram 1 — Sequence Diagram

Shows actor interactions and data flow end-to-end for the primary happy-path scenario described in the issue.

**Instructions:**
1. Identify the actors/participants directly mentioned or clearly implied by the issue (e.g., a named persona, the frontend, a specific API route, a named DB table).
2. Trace the request/response lifecycle: initiating action → component → API endpoint → DB operation → response.
3. Include only steps that are grounded in the issue. Omit any step you cannot name specifically.
4. Use `activate` / `deactivate` to show synchronous processing where applicable.

**Template:**

```mermaid
sequenceDiagram
    autonumber
    actor <ACTOR> as <ACTOR_LABEL>
    participant <COMPONENT> as <COMPONENT_LABEL>
    participant <API_ENDPOINT> as <API_LABEL>
    participant <DB_TABLE> as <DB_LABEL>

    <ACTOR>->><COMPONENT>: <USER_ACTION>
    <COMPONENT>->><API_ENDPOINT>: <REQUEST> (<PARAMS>)
    activate <API_ENDPOINT>
    <API_ENDPOINT>->><DB_TABLE>: <QUERY> (<COLUMNS>)
    <DB_TABLE>-->><API_ENDPOINT>: <RESULT_SET>
    deactivate <API_ENDPOINT>
    <API_ENDPOINT>-->><COMPONENT>: <RESPONSE_SHAPE>
    <COMPONENT>-->><ACTOR>: <UI_OUTCOME>
```

Replace every `<TOKEN>` with the real name from the issue. If a token cannot be filled with a real value, remove that participant or step.

---

## Diagram 2 — Component Architecture Diagram

Shows which files are created or modified, how they connect, and which test files cover them.

**Instructions:**
1. Source every node from the `traceability_matrix`, `api_contract.yaml`, or the issue body. Do not invent file paths.
2. Group nodes by layer: `UI`, `API`, `Service`, `DB`, `Tests`.
3. Draw edges only where a real import, call, or dependency exists.
4. Apply node styles using the color scheme below — every styled node must include an explicit `color` for text readability.

**Color scheme:**

| Node type        | fill      | stroke    | color (text) |
|------------------|-----------|-----------|--------------|
| File to CREATE   | `#dbeafe` | `#2563eb` | `#1e3a8a`    |
| File to MODIFY   | `#fef3c7` | `#d97706` | `#78350f`    |
| Test file        | `#dcfce7` | `#16a34a` | `#14532d`    |
| API endpoint     | `#ede9fe` | `#7c3aed` | `#3b0764`    |
| Database         | `#f3e8ff` | `#9333ea` | `#581c87`    |
| Report/doc       | `#fef9c3` | `#ca8a04` | `#713f12`    |
| Business Rules   | `#fee2e2` | `#dc2626` | `#7f1d1d`    |

Style syntax: `style <NodeId> fill:#dbeafe,stroke:#2563eb,color:#1e3a8a`

**Template:**

```mermaid
flowchart TD
    subgraph UI["UI Layer"]
        <PAGE_FILE>["<file/path/page.tsx"]
        <COMPONENT_FILE>["<file/path/component.tsx>"]
    end
    subgraph API["API Layer"]
        <ROUTE_FILE>["<API_ROUTE> (<METHOD>)"]
    end
    subgraph Service["Service / Logic Layer"]
        <SERVICE_FILE>["<file/path/service.py>"]
    end
    subgraph DB["Database"]
        <TABLE_NAME>[("<TABLE_NAME> table")]
    end
    subgraph Tests["Test Coverage"]
        <TEST_FILE>["<file/path/test_*.py>"]
    end

    <PAGE_FILE> --> <COMPONENT_FILE>
    <COMPONENT_FILE> --> <ROUTE_FILE>
    <ROUTE_FILE> --> <SERVICE_FILE>
    <SERVICE_FILE> --> <TABLE_NAME>
    <TEST_FILE> -.->|covers| <ROUTE_FILE>

    style <PAGE_FILE> fill:#fef3c7,stroke:#d97706,color:#78350f
    style <ROUTE_FILE> fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    style <TABLE_NAME> fill:#f3e8ff,stroke:#9333ea,color:#581c87
    style <TEST_FILE> fill:#dcfce7,stroke:#16a34a,color:#14532d
```

Replace every `<TOKEN>` with a real value. Remove any subgraph or node you cannot ground in a real artifact.

---

## Diagram 3 — User Journey / Interaction Flow

Shows what the persona does step-by-step and what the system returns, ending with acceptance-criteria verification.

**Instructions:**
1. Use the named persona from the issue (e.g., "Auditor", "Clinician", "Admin"). If no persona is named, use the role implied by the acceptance criteria.
2. Map each step to a specific action described in the issue or acceptance criteria.
3. Show branching only where the issue explicitly describes an alternative path (e.g., validation failure, empty state).
4. The final node must be an AC/TC verification node listing the acceptance criteria IDs or short descriptions from the issue.

**Template:**

```mermaid
flowchart TD
    Start(["<PERSONA> opens <FEATURE>"])
    Step1["<ACTION_1> — e.g., applies <FILTER_NAME> filter"]
    Step2["System queries <API_ENDPOINT>"]
    Step3["<RESULT> displayed — e.g., <N> rows matching <CRITERIA>"]
    Branch{{"<VALIDATION_CONDITION>?"}}
    ErrorPath["System shows <ERROR_MESSAGE>"]
    AC(["AC verified: <AC_ID> — <AC_SHORT_DESCRIPTION>"])

    Start --> Step1
    Step1 --> Step2
    Step2 --> Step3
    Step3 --> Branch
    Branch -- "Yes" --> AC
    Branch -- "No" --> ErrorPath
    ErrorPath --> Step1

    style Start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    style AC fill:#dcfce7,stroke:#16a34a,color:#14532d
    style ErrorPath fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
```

Replace every `<TOKEN>` with real values from the issue. Remove the branch/error path if no failure scenario is described.

---

## Output format

Embed each generated diagram in the GitHub comment using mermaid code fences. Label each section clearly:

```
### 📊 Sequence Diagram
```mermaid
<diagram>
```

### 🏗️ Component Architecture
```mermaid
<diagram>
```

### 🗺️ User Journey
```mermaid
<diagram>
```
```

If a diagram cannot be generated confidently, substitute that section with:

> ⚠️ Diagram skipped — insufficient detail in issue to generate accurately.

If all 3 are skipped, omit the entire diagram block from the comment.

---

## Self-check before posting

Run through this checklist for every diagram before posting. If any answer is NO, remove that node or skip the diagram:

- [ ] Does every node name come directly from the issue body, `traceability_matrix`, `api_contract.yaml`, `db_schema.sql`, or the existing codebase?
- [ ] Are all file paths real and verifiable — not invented?
- [ ] Are all API endpoints real — present in `api_contract.yaml` or existing route files?
- [ ] Are all column/field names real — from the issue body or `db_schema.sql`?
- [ ] Are all actor/persona names explicitly stated or unambiguously implied by the issue?
- [ ] Does every `style` declaration include a `color` property for text readability?
- [ ] Are there zero generic placeholder node names (e.g., "Component A", "Service Layer", "Module")?
