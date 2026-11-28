# 09: Frozen evaluations and operating evidence

**What to build:** Run versioned evaluation and scoring CLIs, retain failures and all denominators, expose safe reports, and separate fixture scoring from observed benefit and target attainment.

**Blocked by:** T04, T06, T07, T08.

**Status:** blocked — engineering implemented; local checks passed; application acceptance separate.

**Milestone:** Experimental development only. Recorded filings, synthetic news, local accounts and replayed model output. No deferred/live/paid/release capability.

**Requirements:** REQ-023, REQ-024, REQ-033, REQ-035

**Acceptance scenarios:** AC-023, AC-024.1, AC-024.2, AC-033.1, AC-033.2, AC-033.3, AC-035.1, AC-035.2, AC-035.3

**Design and interaction contracts:** FL-UI-0.1.0 screen/style references as constrained by the effective implementation scope, repaired contract and unchanged requirements. Findings: F32, F38.

**Verification:** Approved public HTTP/browser, CLI, parser/evaluation and native-browser seams as applicable. Real PostgreSQL; raw fixture inputs; literal independent expected outputs. Record failing and passing commands, current artifact versions, failed/blocked checks and proof references. No prototype or replay-only model result establishes production/model/pilot acceptance.

**Completion:** All applicable criteria below have evidence; code review findings repaired and affected checks rerun. Record unverified manual/live/host checks explicitly; a missing mandatory due check prevents a verified-complete verdict.

**Prerequisites:** Dependency tickets complete; configured PostgreSQL and protected external ledger; user-approved test seams. Any firm-connected evidence requires its separately approved rights/configuration.

- [ ] **AC-023** Given The section 11 seeded corpus, role fixtures, fixed clock and named configuration. When Run a frozen manifest with good, failed and retried cases. Try a changed corpus hash. Then Manifest mismatch fails the run. Each attempt has outcome and versions. Failures remain in totals.
- [ ] **AC-024.1** Given The frozen D05 worked example uses minutes and a 20-minute cap. When Run the paired-time scorer on all three assigned pairs, including the missing assisted task. Then Report 2/3 completed, 35% primary reduction, 20% all-assigned sensitivity and one failed assisted task. Label the example synthetic.
- [ ] **AC-024.2** Given Versioned records include a timeout, a missing arm, a recorded manual baseline and a separate empty study. When Produce the session report before the pilot with fixtures; repeat with observed records at pilot exit. Then Retain timed-out attempts, cap and missing reasons, actual denominators and manual baseline. An empty study reports UNMEASURED. Fixture results carry no business-outcome verdict.
- [ ] **AC-033.1** Given Two blinded reviewers receive frozen matched exercises and a rubric with known critical reversals, an omitted risk and reviewer disagreement. When Grade each rationale. Have a third reviewer adjudicate disagreement before unblinding. Recompute paired scores. Then Raw ratings, adjudication and per-broker deltas reproduce the frozen key. A critical error scores zero. The omitted risk reduces the relevant rubric score.
- [ ] **AC-033.2** Given Exactly one assisted rationale is missing; the other 23 assigned pairs are complete. When Compute EV-07 completion, sensitivity and pilot outcome. Then Report 23/24 completed pairs, retain the missing pair in the all-assigned denominator, score its missing arm zero for sensitivity and withhold the improvement claim even if available scores exceed thresholds. A fixture rehearsal proves scoring behavior only.
- [ ] **AC-033.3** Given All 24 fixture pairs are complete, four per broker. Each manual rationale scores 5/8. Each assisted rationale scores 6/8 after adjudication. No critical error occurred. When Score EV-07 and repeat after one assisted rationale incurs a critical factual error. Then The complete clean fixture meets the 1-point paired gain, 6/8 assisted mean and zero-error gates exactly. The altered fixture fails EV-07, scores the affected rationale zero and retains all 24 pairs. Label both verdicts fixture results.
- [ ] **AC-035.1** Given The §10 workload, policy, host, browser versions, five concurrent users, 15,000 documents, staffed schedule and metric methods are declared before the run. When Exercise load, throttling, recovery, outage and retention with expired and held records. Capture denominators, units, elapsed times, cost and policy exceptions. Then The measurement report identifies every applicable target and its evidence. Restricted holds persist. expired records and derived copies are removed as policy requires. Report completeness and operating-target attainment have separate verdicts.
- [ ] **AC-035.2** Given The frozen search P95 target is ≤2.00 s. All other applicable targets are met. When Score reports with search P95 of 2.00 s and 2.01 s. Then 2.00 s is MET. 2.01 s is MISSED even with complete telemetry. Any missed applicable mandatory target fails the operating gate at the milestone where it is due.
- [ ] **AC-035.3** Given An applicable metric lacks its host, policy, staffed window, denominator or required live evidence. When Evaluate the release-scope report. Then Mark that metric UNVERIFIED and hold the applicable gate if no known failure already makes it fail. Retain every unverified metric even when another fails. Record out-of-scope measures separately with the scope reason. A complete report can document a held or failed gate.

## Execution evidence

Implemented in the authorized local experimental scope. Requirement-to-test references, actual pass/failure records and scope limits are in `evidence/requirement-ledger.json`, `evidence/verification-summary.json` and `docs/completion-ledger.md`. Original acceptance checkboxes are intentionally not promoted to full acceptance by fixture evidence. Software implementation is complete; independent corpus, human and operating acceptance evidence is blocked as listed in `docs/readiness.md`. The frozen requirements and supplied receipts remain unchanged.


## Repeatable demo follow-up

The current user-requested demo addendum is implemented and verified within this ticket's existing scope/dependency edges. See `docs/demo-plan.md`, `docs/demo-runbook.md`, `evidence/demo/summary.json` and `docs/demo-review.md` for exact per-type/account/recipe coverage, retained failures and repairs. Original full acceptance criteria and held independent gates remain unchanged.


## Configurable deployment engineering

The operator-owned deployment continuation is implemented and verified. See `docs/deployment-completion.md` and `evidence/deployment/traceability.json`. Original AC statements/statuses remain unchanged. Operator-specific data, rights, identity, manual/human and operating acceptance remain distinct. Deferred exports, alerts, watchlists, transcripts and paid inference remain excluded.
