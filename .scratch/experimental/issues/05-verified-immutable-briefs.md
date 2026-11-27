# 05: Verified immutable briefs

**What to build:** Save distinct research snapshots, inspect and explicitly confirm each material claim, and create fresh revisions for correction without carrying confirmations.

**Blocked by:** T03, T04.

**Status:** done — engineering implemented; local checks passed; application acceptance separate.

**Milestone:** Experimental development only. Recorded filings, synthetic news, local accounts and replayed model output. No deferred/live/paid/release capability.

**Requirements:** REQ-017, REQ-032

**Acceptance scenarios:** AC-017, AC-032

**Design and interaction contracts:** FL-UI-0.1.0 screen/style references as constrained by the effective implementation scope, repaired contract and unchanged requirements. Findings: F02, F18, F19, F20, F21, F22, F37.

**Verification:** Approved public HTTP/browser, CLI, parser/evaluation and native-browser seams as applicable. Real PostgreSQL; raw fixture inputs; literal independent expected outputs. Record failing and passing commands, current artifact versions, failed/blocked checks and proof references. No prototype or replay-only model result establishes production/model/pilot acceptance.

**Completion:** All applicable criteria below have evidence; code review findings repaired and affected checks rerun. Record unverified manual/live/host checks explicitly; a missing mandatory due check prevents a verified-complete verdict.

**Prerequisites:** Dependency tickets complete; configured PostgreSQL and protected external ledger; user-approved test seams. Any firm-connected evidence requires its separately approved rights/configuration.

- [ ] **AC-017** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Save a brief twice with one idempotency key. Reopen after new sources arrive. Then A single immutable revision exists for that key. Evidence and cutoff remain reproducible subject to current rights. Reuse the key with a changed payload and confirm a conflict. Revoke access before identical replay and confirm denial.
- [ ] **AC-032** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Open a draft with two claims. Verify one, attempt submission, then correct the other and submit the resulting revision after verifying both current claims. Change evidence before review. Then Partial verification blocks submission. Each confirmation binds to claim, evidence hash, actor and revision. Editing a claim invalidates its check. Current source and revision checks run atomically on submission and acceptance.

## Execution evidence

Implemented in the authorized local experimental scope. Requirement-to-test references, actual pass/failure records and scope limits are in `evidence/requirement-ledger.json`, `evidence/verification-summary.json` and `docs/completion-ledger.md`. Original acceptance checkboxes are intentionally not promoted to full acceptance by fixture evidence. The frozen requirements and supplied receipts remain unchanged.


## Repeatable demo follow-up

The current user-requested demo addendum is implemented and verified within this ticket's existing scope/dependency edges. See `docs/demo-plan.md`, `docs/demo-runbook.md`, `evidence/demo/summary.json` and `docs/demo-review.md` for exact per-type/account/recipe coverage, retained failures and repairs. Original full acceptance criteria and held independent gates remain unchanged.

## Semantic search follow-up

Reuse this ticket under the latest user authorization. Ordered behavior and additional dependencies are in `docs/semantic-search-plan.md`; implementation/run contracts are in `docs/semantic-search.md`. Original requirement and AC IDs, design authority and application-acceptance gates above remain unchanged. Verification and independent review evidence is being recorded in `evidence/semantic-search`. No external issue was created.

## Verified semantic-search completion

Follow-up engineering and local verification are complete. Exact requirements, unchanged AC IDs, named public tests and receipts: `evidence/semantic-search/traceability.json`; final results/remaining operating limits: `docs/semantic-search-completion.md`. This does not promote original acceptance checkboxes or release gates.
