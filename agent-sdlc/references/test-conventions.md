# Test conventions

- Names: Vitest/Jest/Playwright `[TC-001][AC-001] short behaviour`; pytest `test_TC_001_AC_001_short_behaviour`.
- Every test carries both ids. Tests without ids are reported as untagged by traceability.
- Derive tests from acceptance criteria and the decision brief, NOT from reading the implementation.
- Never loosen an assertion to make a failing test pass; a failing test is a finding for the implementer.
- Tiers: unit (mocks for DB/HTTP), api (real HTTP against backend), e2e (real browser, screenshot per AC).
- Zero tests in an applicable tier is a failure. Not-applicable tiers are recorded by the planner with a reason.
- E2E: no `--headed`; config from env (`BASE_URL`, `API_BASE_URL`); one screenshot at the assertion point.

## Screenshots (E2E)
- Every acceptance criterion verified in a browser (an e2e test that passed) must have at least one screenshot linked to its AC id.
  `build_traceability.py` reports such an AC as 🟡 NO EVIDENCE and TRACEABILITY_PASSED fails. ACs covered only by unit or API tests need no screenshot.
- Enable screenshots in `playwright.config.ts`: `use: { screenshot: 'on' }`. Name the test with its ids so `evidence_copy.py` can link the image.
- Headless is the default. Never pass `--headed` in pipeline runs.

## Assertions that can fail
- A test must fail when the behaviour is broken. Assert the status AND the content (fields, values, counts), not only equality between two calls:
  "returns the same body twice" also passes when both calls return the same error. Pair it with an assertion on the expected content.
- An API test for a new endpoint asserts the success status first (for example 200), then the shape of the body.
