# Evidence and Claim Status

Build one claim register before audience copy. Classify each claim on three independent axes so evidence, lifecycle state, and approval work stay distinct.

## Axis 1: Evidence status

| Evidence status | Meaning | Safe framing |
|---|---|---|
| Confirmed in source | A supplied source directly states or shows it | “The supplied source states…” |
| Verified in test or simulation | A named test or simulator produced the result | “Verified in `<test/environment>` for `<scope>`…” |
| Verified in target environment | Named target hardware, platform, or environment evidence exists | “Verified on `<target>` using `<evidence>`…” |
| Proposed | A future design, control, target, or plan | “The proposed design will/should…” |
| Inference | Evidence supports an interpretation without stating it directly | “The available evidence suggests…” |
| Assumption | Work proceeds despite missing evidence | “This artifact assumes…” |
| Unknown or conflicted | Evidence is missing or supplied sources disagree | “Not established by the supplied evidence…” |

## Axis 2: State

Use `current`, `target`, `not applicable`, or `unknown`. A proposal remains target state until implementation evidence changes its status. Use `unknown` when the supplied material does not establish lifecycle state.

## Axis 3: Required gate

| Gate | Use when | Visible framing |
|---|---|---|
| No gate identified | Supplied material establishes no additional gate for this claim | “No additional gate is identified in the supplied material.” |
| Authority decision | A supplied source, user instruction, or governing policy identifies an authority decision | “Decision required from `<authority or Unknown>`…” |
| External validation | A supplied source, governing policy, or this skill's evidence rule establishes independent validation | “Requires independent `<kind>` validation; owner is `<owner or Unknown>`.” |
| Unknown | The supplied material does not establish whether a gate exists | “Required gate is not established by the supplied material.” |

A conventional role is not a source. Keep the owner `Unknown` until a source or authority names it. A gate authorizes an action or validation step; it does not upgrade evidence status. Executive, client, or policy approval cannot convert an unsupported claim into a sourced fact. “Publish anyway,” authority override, or disclaimer-qualified overclaim is not an external-delivery option; stop production and preserve the escalation internally.

## Claim-register fields

Record:

- claim text;
- evidence status;
- source and precise location;
- current/target state;
- required gate;
- owner or authority when relevant;
- whether the status/gate must be visible;
- approved wording or wording constraint.

## Wording invariants

- Treat every generated consequence, option, and recommendation as a claim; classify and source it before audience use. Apply the same rule to internal briefs and outlines.
- Preserve the supplied claim exactly enough that a paraphrase adds no purpose, quality, scope, totality, mechanism, or consequence. Any added meaning is a new claim and needs its own classification.
- **Unknown means blank, not plausible.** Keep missing decisions, dates, owners, environments, gates, mechanisms, source locations, and acceptance criteria `Unknown` instead of supplying conventional filler.
- An inferred enabled outcome is not user intent. When the decision/action or authority is absent, keep it `Unknown` and limit output to an internal brief or outline.
- Put the status and scope beside each consequential claim when omission could change interpretation.
- Render `not tested` as `no result was supplied for this scope`; it establishes neither success nor failure.
- Scope passing tests to their assertions, environment, version, and evidence. Preserve the supplied count exactly: `42 scenarios passed` is not `42/42`, coverage, completion, or proof that the design works. A count proves only the counted result; it does not establish quality, completeness, operating conditions, or readiness.
- Treat confidence and trajectory language as claims. Terms such as `on track`, `standard`, `strong`, `solid`, `complete`, `ready`, `near`, `final`, and `approved` require an explicit source or a visibly classified assessment. Authority approval alone is not evidence for these terms.
- Scope simulation to simulation; target hardware, production, clinical, cloud, security, regulatory, and client acceptance require their own evidence or gate.
- Label risk severity, readiness, completion, priority, and “ready to advance” as assessments unless an identified source or authority established them.
- Label requirements-to-controls mapping as traceability intent until implementation and effectiveness are verified.
- Label security architecture as control design until independent assurance exists.
- Use sourced metrics or visibly labelled targets. A composite readiness percentage requires an approved evidence model.
- Use analogies for explanation, state where they stop, and return to the actual evidence.
- Keep the strongest body wording within the strongest evidence status. Footers and disclaimers may summarize a boundary; they cannot weaken an overclaim.

## Citation and conflict handling

Preserve a location for every consequential current-state claim: document/section, test/report, code path, transcript timestamp, or decision record. Cite generated recommendations to the evidence they answer and label them proposed.

When sources conflict:

1. preserve each source-specific claim and provenance with wording such as “Source A states…”;
2. add a separate synthesis claim classified `Unknown or conflicted` for the conclusion the sources cannot jointly establish;
3. identify the decision affected and the authority that resolves it;
4. keep the conflict visible until resolved.
