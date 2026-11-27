# 04: Exact financial comparisons

**What to build:** Parse raw filing tables and show exact compatible operands, delta and percentage with both cell locators; withhold unsafe comparisons.

**Blocked by:** T01, T03.

**Status:** done — engineering implemented; local checks passed; application acceptance separate.

**Milestone:** Experimental development only. Recorded filings, synthetic news, local accounts and replayed model output. No deferred/live/paid/release capability.

**Requirements:** REQ-013, REQ-031

**Acceptance scenarios:** AC-013, AC-031

**Design and interaction contracts:** FL-UI-0.1.0 screen/style references as constrained by the effective implementation scope, repaired contract and unchanged requirements. Findings: F13, F14.

**Verification:** Approved public HTTP/browser, CLI, parser/evaluation and native-browser seams as applicable. Real PostgreSQL; raw fixture inputs; literal independent expected outputs. Record failing and passing commands, current artifact versions, failed/blocked checks and proof references. No prototype or replay-only model result establishes production/model/pilot acceptance.

**Completion:** All applicable criteria below have evidence; code review findings repaired and affected checks rerun. Record unverified manual/live/host checks explicitly; a missing mandatory due check prevents a verified-complete verdict.

**Prerequisites:** Dependency tickets complete; configured PostgreSQL and protected external ledger; user-approved test seams. Any firm-connected evidence requires its separately approved rights/configuration.

- [ ] **AC-013** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Calculate a change from known compatible facts. Repeat with incompatible units, mismatched periods and zero prior value. Then Compatible result matches the specified decimal result. Incompatible comparisons are withheld. Zero base yields no percentage. A supported zero-base case still returns the absolute change and a reason for the absent percentage. Check operand locators, formula and rounding.
- [ ] **AC-031** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Parse filing HTML with Revenue in millions, Q2 current/prior = 12/10 and year-to-date current/prior = 22/19. Ask for Q2 year-over-year change. Swap column order, add a similarly named segment row, then remove an essential unit header. Then From raw bytes through the UI, display 12m vs 10m, +2m and +20% for the consolidated row, with both cell locators. Reordering preserves the answer. Missing units block the numeric comparison. A conflicting footnote or unsupported table layout gives an evidence gap.

## Execution evidence

Implemented in the authorized local experimental scope. Requirement-to-test references, actual pass/failure records and scope limits are in `evidence/requirement-ledger.json`, `evidence/verification-summary.json` and `docs/completion-ledger.md`. Original acceptance checkboxes are intentionally not promoted to full acceptance by fixture evidence. The frozen requirements and supplied receipts remain unchanged.


## Repeatable demo follow-up

The current user-requested demo addendum is implemented and verified within this ticket's existing scope/dependency edges. See `docs/demo-plan.md`, `docs/demo-runbook.md`, `evidence/demo/summary.json` and `docs/demo-review.md` for exact per-type/account/recipe coverage, retained failures and repairs. Original full acceptance criteria and held independent gates remain unchanged.

## Verified semantic-search completion

Follow-up engineering and local verification are complete. Exact requirements, unchanged AC IDs, named public tests and receipts: `evidence/semantic-search/traceability.json`; final results/remaining operating limits: `docs/semantic-search-completion.md`. This does not promote original acceptance checkboxes or release gates.
