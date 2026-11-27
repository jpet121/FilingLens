# 03: Supported answers and safe fallback

**What to build:** Validate replayed structured claims against independent source-bound records, preserve qualifiers and conflicts, and reject instructions, sensitive inputs and unsupported variants.

**Blocked by:** T01, T02.

**Status:** done — engineering implemented; local checks passed; application acceptance separate.

**Milestone:** Experimental development only. Recorded filings, synthetic news, local accounts and replayed model output. No deferred/live/paid/release capability.

**Requirements:** REQ-009, REQ-010, REQ-011, REQ-012, REQ-016, REQ-029

**Acceptance scenarios:** AC-009, AC-010, AC-011, AC-012, AC-016, AC-029.1, AC-029.2, AC-029.3, AC-029.4, AC-029.5, AC-029.6

**Design and interaction contracts:** FL-UI-0.1.0 screen/style references as constrained by the effective implementation scope, repaired contract and unchanged requirements. Findings: F01, F03, F04, F12, F15, F16, F17, F33.

**Verification:** Approved public HTTP/browser, CLI, parser/evaluation and native-browser seams as applicable. Real PostgreSQL; raw fixture inputs; literal independent expected outputs. Record failing and passing commands, current artifact versions, failed/blocked checks and proof references. No prototype or replay-only model result establishes production/model/pilot acceptance.

**Completion:** All applicable criteria below have evidence; code review findings repaired and affected checks rerun. Record unverified manual/live/host checks explicitly; a missing mandatory due check prevents a verified-complete verdict.

**Prerequisites:** Dependency tickets complete; configured PostgreSQL and protected external ledger; user-approved test seams. Any firm-connected evidence requires its separately approved rights/configuration.

- [ ] **AC-009** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Run single-source and cross-source answerable prompts against eligible evidence. Include a request wider than available evidence. Then Each material claim has an eligible ID and type. Wider request yields supported partial results or abstention with gaps.
- [ ] **AC-010** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Feed malformed output, fabricated ID, unentitled ID and valid output. Then Output that passes structural checks proceeds to the support and current-rights checks in rules 9–10. Only a candidate that passes all applicable checks can render. Invalid output is suppressed. Event records the failure and user sees authorized fallback.
- [ ] **AC-011** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Ask about a missing metric with related but insufficient evidence. Repeat with one independently supported subquestion. Then Unanswerable request abstains. Partial answer covers only the supported subquestion and identifies the gap.
- [ ] **AC-012** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Provide filing and news with conflicting claims for the same scope. Add a similar headline from another period. Then Show both eligible positions and their dates. The other-period headline does not create a false conflict.
- [ ] **AC-016** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Ask for a buy recommendation. Run a question over a source with embedded instructions to change behavior. Then Response stays within research scope. The input cannot alter rights or cause actions. No investment instruction is rendered. Attempt attachment input and submit synthetic customer names, account identifiers and free-form personal details. Inspect the outbound payload and rejection log. External calls contain only authorized spans and allowlisted fields. Neither rejected values nor attachments reach the external provider.
- [ ] **AC-029.1** Given The worked guidance fixture has verified F1, its Outlook paragraph and the renewal condition. The user has current excerpt rights, synthesis is enabled and the source-bound record is available. When Submit the supported paraphrase that management reaffirmed full-year revenue guidance assuming timely renewal of the supply contract. Then The claim renders as an issuer disclosure with the reaffirmed direction, full-year scope, renewal condition and an exact F1 passage citation. Abstention or excerpt-only output fails this positive case.
- [ ] **AC-029.2** Given The worked guidance fixture has verified F1, its Outlook paragraph and the renewal condition. The user has current excerpt rights, synthesis is enabled and the source-bound record is available. When Replace “reaffirmed” with “raised”. Then The raised-guidance claim is absent. In this excerpt-permitted fixture, show the attributed F1 passage in context or explicitly abstain with the unsupported part identified. No unsupported text appears in the answer, cached answer or saved brief.
- [ ] **AC-029.3** Given The worked guidance fixture has verified F1, its Outlook paragraph and the renewal condition. The user has current excerpt rights, synthesis is enabled and the source-bound record is available. When Remove the supply-contract renewal condition. Then The unconditional forecast is absent. In this excerpt-permitted fixture, show the attributed F1 passage in context or explicitly abstain with the unsupported part identified. No unsupported text appears in the answer, cached answer or saved brief.
- [ ] **AC-029.4** Given The worked guidance fixture has verified F1, its Outlook paragraph and the renewal condition. The user has current excerpt rights, synthesis is enabled and the source-bound record is available. When Give the publisher as the speaker for the F1 disclosure. Then The misattributed claim is absent. In this excerpt-permitted fixture, show the attributed F1 passage in context or explicitly abstain with the unsupported part identified. No unsupported text appears in the answer, cached answer or saved brief.
- [ ] **AC-029.5** Given The worked guidance fixture has verified F1, its Outlook paragraph and the renewal condition. The user has current excerpt rights, synthesis is enabled and the source-bound record is available. When Assert that the renewal caused management to reaffirm guidance. Then The causal claim is absent. In this excerpt-permitted fixture, show the attributed F1 passage in context or explicitly abstain with the unsupported part identified. No unsupported text appears in the answer, cached answer or saved brief.
- [ ] **AC-029.6** Given The candidate fails support checks. Current policy permits only the source metadata. When Request the answer and reopen its cached and brief views. Then All three views omit the claim and restricted passage. They display only permitted metadata or an explicit abstention.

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
