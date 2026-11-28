# 08: Rights, holds and backup recovery

**What to build:** Recheck current rights on every projection and replay, apply approved administrative controls and holds, and restore in maintenance with external revocation replay before reopening.

**Blocked by:** T02, T06, T07.

**Status:** done — engineering implemented; local checks passed; application acceptance separate.

**Milestone:** Experimental development only. Recorded filings, synthetic news, local accounts and replayed model output. No deferred/live/paid/release capability.

**Requirements:** REQ-001, REQ-020, REQ-025, REQ-028

**Acceptance scenarios:** AC-001, AC-020, AC-025, AC-028

**Design and interaction contracts:** FL-UI-0.1.0 screen/style references as constrained by the effective implementation scope, repaired contract and unchanged requirements. Findings: F05, F16, F17, F21, F26, F27, F28, F29, F32, F35, F37.

**Verification:** Approved public HTTP/browser, CLI, parser/evaluation and native-browser seams as applicable. Real PostgreSQL; raw fixture inputs; literal independent expected outputs. Record failing and passing commands, current artifact versions, failed/blocked checks and proof references. No prototype or replay-only model result establishes production/model/pilot acceptance.

**Completion:** All applicable criteria below have evidence; code review findings repaired and affected checks rerun. Record unverified manual/live/host checks explicitly; a missing mandatory due check prevents a verified-complete verdict.

**Prerequisites:** Dependency tickets complete; configured PostgreSQL and protected external ledger; user-approved test seams. Any firm-connected evidence requires its separately approved rights/configuration.

- [ ] **AC-001** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Seed entitled, unentitled and differently scoped users. Request sources, reviews and admin state through direct endpoints. Then Authorized actions succeed. Missing rights or out-of-scope IDs yield denial with zero source content. Repeat with display-only rights. Inspect outbound embedding and inference payloads, retry queues and cache reads. Zero restricted bytes reach an unauthorized endpoint. With encryption enabled, inspect transport negotiation and storage configuration for each protected store. Confirm denied calls leave no readable payload.
- [ ] **AC-020** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Run ingest, query, validation, review and control actions, including a denial. Then Trace links events and versions to outcomes. Logs exclude credentials and raw restricted text. Unauthorized audit access fails.
- [ ] **AC-025** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Restore a backup after simulated loss. Apply revocations since backup before reopening. Then Search, reviews and rights reconcile. Revoked text stays blocked. Recovery time and loss window meet section 10 targets.
- [ ] **AC-028** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Revoke a source with warm cache, saved briefs and index hits. Race a read with the committed rights update. Then Reads after revocation expose no restricted text or derived claims. Re-index cleanup is traceable and holds follow policy.

## Execution evidence

Implemented in the authorized local experimental scope. Requirement-to-test references, actual pass/failure records and scope limits are in `evidence/requirement-ledger.json`, `evidence/verification-summary.json` and `docs/completion-ledger.md`. Original acceptance checkboxes are intentionally not promoted to full acceptance by fixture evidence. The frozen requirements and supplied receipts remain unchanged.


## Repeatable demo follow-up

The current user-requested demo addendum is implemented and verified within this ticket's existing scope/dependency edges. See `docs/demo-plan.md`, `docs/demo-runbook.md`, `evidence/demo/summary.json` and `docs/demo-review.md` for exact per-type/account/recipe coverage, retained failures and repairs. Original full acceptance criteria and held independent gates remain unchanged.

## Semantic search follow-up

Reuse this ticket under the latest user authorization. Ordered behavior and additional dependencies are in `docs/semantic-search-plan.md`; implementation/run contracts are in `docs/semantic-search.md`. Original requirement and AC IDs, design authority and application-acceptance gates above remain unchanged. Verification and independent review evidence is being recorded in `evidence/semantic-search`. No external issue was created.

## Verified semantic-search completion

Follow-up engineering and local verification are complete. Exact requirements, unchanged AC IDs, named public tests and receipts: `evidence/semantic-search/traceability.json`; final results/remaining operating limits: `docs/semantic-search-completion.md`. This does not promote original acceptance checkboxes or release gates.


## Configurable deployment engineering

The operator-owned deployment continuation is implemented and verified. See `docs/deployment-completion.md` and `evidence/deployment/traceability.json`. Original AC statements/statuses remain unchanged. Operator-specific data, rights, identity, manual/human and operating acceptance remain distinct. Deferred exports, alerts, watchlists, transcripts and paid inference remain excluded.
