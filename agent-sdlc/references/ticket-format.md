# What a ticket must contain (checked by sdlc-context)

Title, persona ("As a ..."), numbered acceptance criteria (testable, one behaviour each), optional test cases.
Missing criteria → stop and ask; never invent them. Criteria become `AC-001…` in order; ticket-provided
test cases become `TC-001…`. Map each AC to a requirement label (`FR-xxx`) when the ticket has one.
Weak criteria ("fast", "nice") are flagged back to the user, not silently rewritten.
