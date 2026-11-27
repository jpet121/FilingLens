# 02: News lineage and resilient ingestion

**What to build:** Ingest synthetic news versions, reproduce full/reduced archive cutoffs, show coverage, enforce aggregate pacing, Retry-After and permanent quarantine.

**Blocked by:** T01.

**Status:** done — engineering implemented; local checks passed; application acceptance separate.

**Milestone:** Experimental development only. Recorded filings, synthetic news, local accounts and replayed model output. No deferred/live/paid/release capability.

**Requirements:** REQ-003, REQ-005, REQ-021, REQ-030

**Acceptance scenarios:** AC-003, AC-005.1, AC-005.2, AC-005.3, AC-021, AC-030

**Design and interaction contracts:** FL-UI-0.1.0 screen/style references as constrained by the effective implementation scope, repaired contract and unchanged requirements. Findings: F04, F07, F10, F11, F13, F17, F23, F25, F34.

**Verification:** Approved public HTTP/browser, CLI, parser/evaluation and native-browser seams as applicable. Real PostgreSQL; raw fixture inputs; literal independent expected outputs. Record failing and passing commands, current artifact versions, failed/blocked checks and proof references. No prototype or replay-only model result establishes production/model/pilot acceptance.

**Completion:** All applicable criteria below have evidence; code review findings repaired and affected checks rerun. Record unverified manual/live/host checks explicitly; a missing mandatory due check prevents a verified-complete verdict.

**Prerequisites:** Dependency tickets complete; configured PostgreSQL and protected external ledger; user-approved test seams. Any firm-connected evidence requires its separately approved rights/configuration.

- [ ] **AC-003** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Load a licensed fixture, duplicate delivery, correction and unapproved source. Then One logical item retains ordered versions. Unapproved text is excluded from storage and indexing.
- [ ] **AC-005.1** Given Two workers share one source policy and a fixed clock. The fixture cap is five requests in any rolling one-second interval (t−1 s, t]. When Queue six eligible requests together and record send times and request identity. Then At most five requests leave both workers combined in each interval. The sixth waits until capacity returns. Each request carries the configured application contact. An over-cap send fails the case.
- [ ] **AC-005.2** Given One source returns 429 with a valid Retry-After delay, then accepts a retry. A second case times out. When Advance the clock before and at retry eligibility. Continue another healthy source. Then No 429 retry leaves before the declared delay. Transient retries follow the configured backoff and source cap. The healthy source continues.
- [ ] **AC-005.3** Given A source delivers a permanently malformed record. When Process the record and inspect search, queue and operator state. Then The record is quarantined, has an operator-visible reason, stays outside the searchable corpus and leaves the transient retry queue.
- [ ] **AC-021** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Run a query across healthy, missing and stale sources at the freshness boundary. Then Report coverage for the selected scope. Distinguish no results from stale or unavailable source. At exactly 60 minutes show the measured lag. Above 60 minutes or on a failed feed, display degradation. Check cutoff and displayed time zone after reset and resubmission.
- [ ] **AC-030** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Run both archives at all applicable cutoffs in the worked case. Include an item whose only proof is a capture at 10:05. Then Match each expected claim, gap and eligible version. Capture-only bytes are unavailable at 10:04:59 and eligible at 10:05 if otherwise permitted.

## Execution evidence

Implemented in the authorized local experimental scope. Requirement-to-test references, actual pass/failure records and scope limits are in `evidence/requirement-ledger.json`, `evidence/verification-summary.json` and `docs/completion-ledger.md`. Original acceptance checkboxes are intentionally not promoted to full acceptance by fixture evidence. The frozen requirements and supplied receipts remain unchanged.


## Repeatable demo follow-up

The current user-requested demo addendum is implemented and verified within this ticket's existing scope/dependency edges. See `docs/demo-plan.md`, `docs/demo-runbook.md`, `evidence/demo/summary.json` and `docs/demo-review.md` for exact per-type/account/recipe coverage, retained failures and repairs. Original full acceptance criteria and held independent gates remain unchanged.
