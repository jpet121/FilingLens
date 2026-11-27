# Implementation code review and repairs

Invoked the installed `mattpocock-skills:code-review` instructions at `C:/Users/jpetr/.codex/plugins/cache/mattpocock/mattpocock-skills/1.3.2/skills/engineering/code-review/SKILL.md`. Two fresh parallel agents reviewed Standards and Spec independently. Fixed point: `input-baseline` (`cb73f402f9546d7e7444ba4ee65821e675657035`); command: `git diff input-baseline...HEAD`. The ref resolved and the diff was nonempty. Reviewed implementation HEAD: `2ab24d2`; preceding commits: `2660b4d`, `dcdd8eb`. The originating spec and local tracker were supplied, so neither axis was skipped.

Standards sources: `CODING_STANDARDS.md` and the skill's complete twelve-smell heuristic baseline. Spec sources: unchanged accepted `specs/frozen/REQUIREMENTS.md`, effective owner-authorized `IMPLEMENTATION_SCOPE.md`, repaired contract, verification deltas, accepted screen/style contracts and approved eleven-ticket plan. Historical compilation holds and unavailable firm/human evidence were not mistaken for software findings.

## Standards

Documented breaches against `CODING_STANDARDS.md`:

- **[P1] Recovery accepts a truncated external ledger** — `filinglens/recovery.py:39–89,128–144`. `replay_controls()` authenticates the surviving chain but never binds it to the snapshot or current database cursor; it replaces `ledger_cursor` unconditionally. A valid older ledger prefix can overwrite a newer revoked policy from the snapshot and reopen serving. This breaches “Authenticate and authorize every request; roles never imply source rights.” Validate both saved cursors against the external chain before replacing state, and retain the maintenance fence on mismatch.
- **[P1] Default access logs retain rejected input** — `scripts/dev.py:215–231` starts Uvicorn without disabling or sanitizing access logging. The installed runtime defaults `access_log=True` and logs the complete path with query string. Rejected issuer aliases and unknown path inputs therefore enter logs, contrary to “Keep credentials, rejected inputs and restricted text out of logs.” Disable access logging or provide a path-only allowlisted logger.
- **[P2] Reservation commits without an audit event** — `filinglens/runner.py:129–155` commits the budget reservation and attempt record, with the audit deferred until settlement. A crash leaves committed state without its corresponding audit. This violates “Transactions must couple state, replay receipts and audit.” Write a reservation audit in that transaction.
- **[P2] Operations exposes evidence identifiers without source rights** — `filinglens/app.py:396` returns raw attempt records, including `evidence_ids`, to operator/compliance/owner identities whose issuer grants are empty. This violates “roles never imply source rights.” Project operational fields explicitly and redact source-linked identifiers.

Judgment call: **Possible Duplicated Code** — `filinglens/research.py:242` and `filinglens/recovery.py:70` repeat `old.update(successor_at=…, replaced_by=…)`, followed by source persistence and catalog updates. Extract the lineage transition into a shared domain operation so ingestion and recovery preserve identical invariants.

Four documented breaches; one heuristic. Findings describe the reviewed implementation before repairs.

## Spec

1. **[P1] Stale callbacks can restore revoked content.** `static/desk.js:77` (`openEvidence`) and `:258` (`showBrief`) populate protected DOM after awaiting responses without checking the generation/fence. Delaying an authorized evidence response, receiving `checkFence` invalidation, then releasing that response repopulates the cleared modal. `VERIFICATION_DELTAS.md:7`: “Test role removal and old fragment/cache callbacks”; `REPAIRED_CONTRACT.md:85`: “discard any stale UI projection as soon as the application receives a rights or control invalidation.” Bind every protected async callback to the captured access generation.
2. **[P1] Unrelated units authorize an incorrect financial calculation.** `filinglens/financial.py:143` searches the whole document for “USD in millions,” then `:201` scales relevant cells by one million. Replacing the fixture's local unit with thousands and appending an unrelated millions aside returns no gap and current revenue `12000000`, a 1,000× error. `REQUIREMENTS.md:203`: “Compare values only when … currency and scale are compatible”; `VERIFICATION_DELTAS.md:11`: “Verify … complete header path … unit, scale.” Resolve units against the applicable table and reject conflicting context.
3. **[P2] Unsupported subquestions can receive a complete-answer status.** `filinglens/claims.py:353` sets `answered`; `:419` recognizes only six missing metrics. “What is full-year revenue guidance and dividend policy?” returns `answered`, empty gaps and only guidance. `REQUIREMENTS.md:273`: “Wider request yields supported partial results or abstention with gaps”; `REPAIRED_CONTRACT.md:59`: “No unresolved material subquestion … presented as settled.” Require complete recognized intent coverage or conservatively return partial with the unsupported remainder.

No unasked scope creep identified. Unmeasured model, human accessibility, pilot and firm acceptance outcomes remain evidence limitations.

**Original review totals:** Standards 4 documented findings plus 1 heuristic, worst P1; Spec 3 findings, worst P1. The two axes remain separate.

## Repairs and verification

| Axis / finding | Repair | Actual evidence |
|---|---|---|
| Standards: truncated ledger | Verify current database and snapshot cursors against authenticated external-ledger prefixes before replacing state; retain maintenance on mismatch. | `test_truncated_external_ledger_cannot_reopen_an_old_snapshot`; ordinary post-backup revocation restore regression. |
| Standards: access logs | Shipped launcher passes `--no-access-log`; sanitized HTTP failure boundary suppresses exception/payload traceback disclosure. | Running launcher command; verified HTTPS; public database-outage typed-error regression. |
| Standards: reservation audit | Record `provider_reserved` in the same transaction as reservation and attempt. | Public audit/attempt journeys and concurrent cap regression; source inspection. |
| Standards: operations identifiers | Operations projects attempt evidence IDs as an empty list, preserving operational amounts/status. | `test_operations_does_not_expose_attempt_evidence_ids`. |
| Standards heuristic: lineage duplication | Shared `apply_successor` transitions parents and numeric children during ingest and restore. | Financial ingestion, accepted correction and restore regressions. |
| Spec: stale callbacks | Decode protected responses and check captured generation before returning them to any DOM callback; order overlapping fence polls. | Chrome and Edge delayed genuine evidence and brief responses with a received test invalidation: `evidence/browser/stale-response-races.json`. Separate server-side revocation/race tests apply. |
| Spec: financial units | Associate units with table text or its preceding local context; unrelated later document units cannot authorize scaling. | Literal wrong-scale fixture failed before repair and passes afterward; parser/cell boundary suite. |
| Spec: incomplete intent | Closed intent coverage for both guidance and financial rendering. Unrecognized requests yield partial results or abstention plus a gap. | Dividend-policy and EBITDA regressions, supported guidance/numeric positive cases. |

All four new public regression tests failed before repair (`evidence/review-regressions-red.txt`). The affected 40-test run passed (`repair-tests.xml`); final affected checks and review follow-up are recorded in `verification-summary.json` and `review-follow-up.md`. The original 76-test full suite passed before these repairs. Repeated browser tasks passed in Chrome and Edge at native 100% and 200% zoom. No review finding is closed by prototype evidence or an invented acceptance receipt.
