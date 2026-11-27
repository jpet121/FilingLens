# 06: Scoped supervisor review

**What to build:** Submit fully verified revisions, accept or return once with actor separation and concurrency protection, and preserve history when acceptance is superseded.

**Blocked by:** T05.

**Status:** done — engineering implemented; local checks passed; application acceptance separate.

**Milestone:** Experimental development only. Recorded filings, synthetic news, local accounts and replayed model output. No deferred/live/paid/release capability.

**Requirements:** REQ-018, REQ-019

**Acceptance scenarios:** AC-018, AC-019

**Design and interaction contracts:** FL-UI-0.1.0 screen/style references as constrained by the effective implementation scope, repaired contract and unchanged requirements. Findings: F05, F06, F19, F20, F21, F22, F37.

**Verification:** Approved public HTTP/browser, CLI, parser/evaluation and native-browser seams as applicable. Real PostgreSQL; raw fixture inputs; literal independent expected outputs. Record failing and passing commands, current artifact versions, failed/blocked checks and proof references. No prototype or replay-only model result establishes production/model/pilot acceptance.

**Completion:** All applicable criteria below have evidence; code review findings repaired and affected checks rerun. Record unverified manual/live/host checks explicitly; a missing mandatory due check prevents a verified-complete verdict.

**Prerequisites:** Dependency tickets complete; configured PostgreSQL and protected external ledger; user-approved test seams. Any firm-connected evidence requires its separately approved rights/configuration.

- [ ] **AC-018** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Submit a draft and review as in-scope supervisor. Attempt self-review and simultaneous conflicting decisions. Then Only one valid decision persists. Self-review is denied. Return requires a reason. Replay submit and review with identical and changed payloads. Check that duplicate requests cannot add transitions. A stale expected revision returns a conflict. On interruption, the decision and audit event both commit or neither commits.
- [ ] **AC-019** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Accept a brief, then edit it or invalidate one of its source versions. Then Affected prior acceptance is superseded and visible. An unrelated brief retains its current state.

## Execution evidence

Implemented in the authorized local experimental scope. Requirement-to-test references, actual pass/failure records and scope limits are in `evidence/requirement-ledger.json`, `evidence/verification-summary.json` and `docs/completion-ledger.md`. Original acceptance checkboxes are intentionally not promoted to full acceptance by fixture evidence. The frozen requirements and supplied receipts remain unchanged.


## Repeatable demo follow-up

The current user-requested demo addendum is implemented and verified within this ticket's existing scope/dependency edges. See `docs/demo-plan.md`, `docs/demo-runbook.md`, `evidence/demo/summary.json` and `docs/demo-review.md` for exact per-type/account/recipe coverage, retained failures and repairs. Original full acceptance criteria and held independent gates remain unchanged.
