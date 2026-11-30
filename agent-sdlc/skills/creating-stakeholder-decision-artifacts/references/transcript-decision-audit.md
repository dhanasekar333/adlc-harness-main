# Transcript Decision Audit

Use this reference when auditing meeting transcripts, call notes, automated recaps, or AI-generated action-item lists.

## Core rule

Treat the timed transcript as the primary record and the generated recap as a claim set to verify. Do not promote:

- a proposal into an agreement;
- permission into a commitment;
- current activity into completion;
- a reported concern into verified risk;
- a benefit hypothesis into an outcome;
- a named dependency into an accepted assignment.

## 1. Validate transcript completeness first

For structured transcript exports, check before interpreting content:

- segment indices are contiguous;
- timestamps are ordered;
- segments/sentences are non-empty;
- first and last timed speech align with the advertised duration;
- the final utterance is complete;
- long gaps, speaker-label splices, and malformed fragments are identified;
- transcript status and UI status do not conflict.

Report exact coverage and limitations. A structurally coherent export is not audio-level proof of completeness.

## 2. Build a supported participant map

For each speaker, record:

- raw transcript label;
- supported identity;
- supported role/affiliation;
- exact self-identification timestamp.

Do not infer titles from authority or talk time. List referenced non-speakers separately with only the involvement stated in the transcript. Flag likely speaker-label splices rather than silently repairing them.

## 3. Extract claims by status

Classify every consequential statement:

| Class | Test |
|---|---|
| Decision/agreement | A participant with authority states the direction, or another participant explicitly accepts it. |
| Active work | Work is reported as underway; this is not completion or approval. |
| Proposal | Future direction is advocated, qualified, or explicitly called proposed. |
| Commitment/action | A speaker accepts a concrete future action. |
| Requested dependency | Someone names another person as provider/owner, but that person does not accept during the meeting. |
| Current-state assertion | A participant reports a fact; preserve it as attributed unless independently verified. |
| Open question | The discussion does not resolve the interface, owner, gate, schedule, or acceptance criterion. |

Keep sentence-level timestamps when available. Use short quotes only when wording such as “we hope,” “I need to,” “can share,” or “we are testing” determines the classification.

## 4. Audit action items without inventing ownership

Every action row should include:

- exact timestamp;
- action;
- owner stated in the transcript;
- status: explicit, conditional, requested-but-unaccepted, proposed, underway, or unassigned;
- dependency or gate.

Use `Unassigned` or `No accepted owner` instead of inferring a conventional role. Separate explicit actions from items an automated recap labels as actions but the transcript does not.

## 5. Compare generated summaries claim by claim

Look specifically for these recap failure modes:

- “agreed” when only one participant advocated;
- “will” when the transcript says “could,” “may,” “hope,” or “proposed”;
- “owner will do X” when the transcript only grants permission;
- “ready,” “complete,” “secure,” or “compliant” without verification;
- multiple statements from different times merged into one stronger claim;
- generated benefits such as seamlessness, risk reduction, or reliability;
- incorrect counterparty, owner, or timestamp;
- historical or unimplemented requirements presented as current controls.

For each discrepancy, cite the recap wording, the transcript-supported correction, and the exact timestamp.

## 6. Normalize terminology conservatively

Create a terminology table with:

- canonical form;
- observed variants/transcription errors;
- supporting timestamps/context;
- qualification level.

Normalize only when repetition, self-identification, meeting title, or architecture context supports it. If a name appears once, preserve it as `transcription unverified`. Do not collapse two component names into one when the speaker alternates between them ambiguously.

## Recommended report structure

1. Scope and evidence boundary
2. Completeness assessment
3. Speaker mapping and participants
4. Chronological topic outline
5. Explicit decisions and agreements
6. Proposed but unapproved directions
7. Action-item register
8. Dependencies, blockers, risks, and open questions
9. Terminology normalization
10. Generated-summary contradictions
11. Bottom-line audit

## Quality gate

Before delivery, verify that:

- every decision and action has a timestamp;
- every action has a transcript-supported owner status;
- proposals remain visibly proposed;
- permissions are not commitments;
- risks are attributed unless independently verified;
- missing owners, dates, gates, and acceptance criteria remain unknown;
- transcript-completeness limitations are visible;
- generated-summary overclaims are explicitly corrected.
