# 01: Authorized filing research

**What to build:** Ingest recorded filing bytes atomically, resolve dated issuer identities, search eligible passages, and inspect exact evidence through authenticated JSON and browser views.

**Blocked by:** None (can start immediately).

**Status:** done — engineering implemented; local checks passed; application acceptance separate.

**Milestone:** Experimental development only. Recorded filings, synthetic news, local accounts and replayed model output. No deferred/live/paid/release capability.

**Requirements:** REQ-001, REQ-002, REQ-004, REQ-006, REQ-007, REQ-008, REQ-014, REQ-020

**Acceptance scenarios:** AC-001, AC-002, AC-004, AC-006, AC-007, AC-008, AC-014, AC-020

**Design and interaction contracts:** FL-UI-0.1.0 screen/style references as constrained by the effective implementation scope, repaired contract and unchanged requirements. Findings: F02, F04, F10, F11, F13, F16, F17, F21, F23, F25, F27, F28, F29, F32, F33, F35, F36, F37.

**Verification:** Approved public HTTP/browser, CLI, parser/evaluation and native-browser seams as applicable. Real PostgreSQL; raw fixture inputs; literal independent expected outputs. Record failing and passing commands, current artifact versions, failed/blocked checks and proof references. No prototype or replay-only model result establishes production/model/pilot acceptance.

**Completion:** All applicable criteria below have evidence; code review findings repaired and affected checks rerun. Record unverified manual/live/host checks explicitly; a missing mandatory due check prevents a verified-complete verdict.

**Prerequisites:** Dependency tickets complete; configured PostgreSQL and protected external ledger; user-approved test seams. Any firm-connected evidence requires its separately approved rights/configuration.

- [ ] **AC-001** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Seed entitled, unentitled and differently scoped users. Request sources, reviews and admin state through direct endpoints. Then Authorized actions succeed. Missing rights or out-of-scope IDs yield denial with zero source content. Repeat with display-only rights. Inspect outbound embedding and inference payloads, retry queues and cache reads. Zero restricted bytes reach an unauthorized endpoint. With encryption enabled, inspect transport negotiation and storage configuration for each protected store. Confirm denied calls leave no readable payload.
- [ ] **AC-002** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Load valid 10-K, 10-Q, 8-K and amendment fixtures plus a missing-accession record. Then Valid records preserve accession, acceptance time and locators. Missing accession fails intake without a searchable record. Replay an unlisted form. It creates no searchable record.
- [ ] **AC-004** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Interrupt between parsing and commit. Retry the same version concurrently. Then Results expose old or fully committed state. Exactly one committed version and checkpoint advancement appear after retry.
- [ ] **AC-006** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Query an exact CIK, an ambiguous symbol, and an inactive alias outside its effective dates. Then Exact CIK resolves. Ambiguity prompts for selection. Out-of-period alias cannot silently resolve.
- [ ] **AC-007** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Query sources immediately before, at and after the cutoff. Include revoked rights and uncertain historical availability. Then Exactly-at-cutoff eligible items may rank. Future, revoked and unverified-availability items are excluded before ranking.
- [ ] **AC-008** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Repeat a query with pinned corpus/configuration and a score tie. Repeat against an empty eligible scope. Then Ordered evidence IDs repeat with stable tie resolution. Empty scope returns no candidates and a reason.
- [ ] **AC-014** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Open a claim's passage. Repeat after source revocation and with a broken original link. Then Passage text and locator match the exact version where allowed. Revocation denies passage. A broken link has a clear unavailable state.
- [ ] **AC-020** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Run ingest, query, validation, review and control actions, including a denial. Then Trace links events and versions to outcomes. Logs exclude credentials and raw restricted text. Unauthorized audit access fails.

## Execution evidence

Implemented in the authorized local experimental scope. Requirement-to-test references, actual pass/failure records and scope limits are in `evidence/requirement-ledger.json`, `evidence/verification-summary.json` and `docs/completion-ledger.md`. Original acceptance checkboxes are intentionally not promoted to full acceptance by fixture evidence. The frozen requirements and supplied receipts remain unchanged.

## Follow-up repair — short change questions

Reuse this ticket for the reported `What changed?` empty-result regression. Keep the same accepted scope, requirement IDs, public HTTP/browser seams and comparison point. Retrieve only eligible entitled current passages for a general issuer overview, retain independently verified statements/conflicts, and identify the missing comparison baseline. A specific unsupported topic must not turn into a guidance answer. Preserve cutoff, revocation, metadata-only and synthesis-disabled behavior. Source-health presentation must disclose historical examples and retain actual age/health semantics. Evidence: `evidence/followup-change-request/`. No frozen requirement or prior receipt changes.


## Repeatable demo follow-up

The current user-requested demo addendum is implemented and verified within this ticket's existing scope/dependency edges. See `docs/demo-plan.md`, `docs/demo-runbook.md`, `evidence/demo/summary.json` and `docs/demo-review.md` for exact per-type/account/recipe coverage, retained failures and repairs. Original full acceptance criteria and held independent gates remain unchanged.

## Semantic search follow-up

Reuse this ticket under the latest user authorization. Ordered behavior and additional dependencies are in `docs/semantic-search-plan.md`; implementation/run contracts are in `docs/semantic-search.md`. Original requirement and AC IDs, design authority and application-acceptance gates above remain unchanged. Verification and independent review evidence is being recorded in `evidence/semantic-search`. No external issue was created.

## Verified semantic-search completion

Follow-up engineering and local verification are complete. Exact requirements, unchanged AC IDs, named public tests and receipts: `evidence/semantic-search/traceability.json`; final results/remaining operating limits: `docs/semantic-search-completion.md`. This does not promote original acceptance checkboxes or release gates.


## Configurable deployment engineering

The operator-owned deployment continuation is implemented and verified. See `docs/deployment-completion.md` and `evidence/deployment/traceability.json`. Original AC statements/statuses remain unchanged. Operator-specific data, rights, identity, manual/human and operating acceptance remain distinct. Deferred exports, alerts, watchlists, transcripts and paid inference remain excluded.
