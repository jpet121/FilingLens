# 07: Provider limits and incident controls

**What to build:** Enforce attempt budgets and one deadline with allowed retry, preserve search fallback, persist distinct-request incident stops, and require bound Owner restoration evidence.

**Blocked by:** T03.

**Status:** done — engineering implemented; local checks passed; application acceptance separate.

**Milestone:** Experimental development only. Recorded filings, synthetic news, local accounts and replayed model output. No deferred/live/paid/release capability.

**Requirements:** REQ-015, REQ-022, REQ-027, REQ-034

**Acceptance scenarios:** AC-015, AC-022, AC-027, AC-034

**Design and interaction contracts:** FL-UI-0.1.0 screen/style references as constrained by the effective implementation scope, repaired contract and unchanged requirements. Findings: F08, F16, F23, F24, F26, F27, F33, F34.

**Verification:** Approved public HTTP/browser, CLI, parser/evaluation and native-browser seams as applicable. Real PostgreSQL; raw fixture inputs; literal independent expected outputs. Record failing and passing commands, current artifact versions, failed/blocked checks and proof references. No prototype or replay-only model result establishes production/model/pilot acceptance.

**Completion:** All applicable criteria below have evidence; code review findings repaired and affected checks rerun. Record unverified manual/live/host checks explicitly; a missing mandatory due check prevents a verified-complete verdict.

**Prerequisites:** Dependency tickets complete; configured PostgreSQL and protected external ledger; user-approved test seams. Any firm-connected evidence requires its separately approved rights/configuration.

- [ ] **AC-015** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Inject provider timeout, malformed response and disabled synthesis. Then Each path keeps authorized search usable when retrieval is healthy and incident controls permit it. The user sees a reason and no partial model text.
- [ ] **AC-022** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Toggle synthesis while a model call is in flight. Attempt toggle as a representative. Then Authorized switch stops new calls and suppresses late generated answers. Search works. Unauthorized toggle is denied.
- [ ] **AC-027** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Run a request at input or evidence limits. Simulate timeout and two simultaneous requests near monthly cap. Then Excess input receives field feedback. A capped or expired request falls back to search. Reservations keep attempted calls within cap. Test exactly at and one unit over each configured limit. Inspect the monetary reservation and charge ledger during a retry. At 15 seconds suppress late output and record a single terminal status.
- [ ] **AC-034** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Inject one critical served answer, a restricted search excerpt, then isolated and consecutive contained validation failures at the rolling-window boundary. Restart during a stop. Then Section 13 actions apply to the affected surface. Persisted stop survives restart. Requests in flight recheck controls before display. Restoration requires the listed evidence. Use three distinct rejected requests at minutes 0, 5 and 10, then repeat with the last request just outside the window. Only the first sequence trips the threshold. Insert a success in a separate run and confirm the sequence resets.

## Execution evidence

Implemented in the authorized local experimental scope. Requirement-to-test references, actual pass/failure records and scope limits are in `evidence/requirement-ledger.json`, `evidence/verification-summary.json` and `docs/completion-ledger.md`. Original acceptance checkboxes are intentionally not promoted to full acceptance by fixture evidence. The frozen requirements and supplied receipts remain unchanged.


## Repeatable demo follow-up

The current user-requested demo addendum is implemented and verified within this ticket's existing scope/dependency edges. See `docs/demo-plan.md`, `docs/demo-runbook.md`, `evidence/demo/summary.json` and `docs/demo-review.md` for exact per-type/account/recipe coverage, retained failures and repairs. Original full acceptance criteria and held independent gates remain unchanged.


## Configurable deployment engineering

The operator-owned deployment continuation is implemented and verified. See `docs/deployment-completion.md` and `evidence/deployment/traceability.json`. Original AC statements/statuses remain unchanged. Operator-specific data, rights, identity, manual/human and operating acceptance remain distinct. Deferred exports, alerts, watchlists, transcripts and paid inference remain excluded.
