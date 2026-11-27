# Ticket completion ledger

All eleven approved tickets were implemented in dependency order. `done` below means engineering and the listed local checks are complete; it does not close application acceptance. T09 and T10 retain `blocked` tracker status because independent acceptance evidence is missing, despite completed software/tooling. No deferred milestone was implemented.

| Ticket | Engineering / local verification | Acceptance and remaining evidence |
|---|---|---|
| T01 — Authorized filing research | Implemented; listed checks passed | Separate application acceptance; see requirement ledger. |
| T02 — News lineage and resilient ingestion | Implemented; listed checks passed | Separate application acceptance; see requirement ledger. |
| T03 — Supported answers and safe fallback | Implemented; listed checks passed | Separate application acceptance; see requirement ledger. |
| T04 — Exact financial comparisons | Implemented; listed checks passed | Separate application acceptance; see requirement ledger. |
| T05 — Verified immutable briefs | Implemented; listed checks passed | Separate application acceptance; see requirement ledger. |
| T06 — Scoped supervisor review | Implemented; listed checks passed | Separate application acceptance; see requirement ledger. |
| T07 — Provider limits and incident controls | Implemented; listed checks passed | Separate application acceptance; see requirement ledger. |
| T08 — Rights, holds and backup recovery | Implemented; listed checks passed | Separate application acceptance; see requirement ledger. |
| T09 — Frozen evaluations and operating evidence | Implemented; listed checks passed | Independent corpus/pilot evidence held. |
| T10 — Accessible journeys and milestone verification | Implemented; listed checks passed | Manual assistive-technology and representative operating acceptance held. |
| T11 — Review, repair and reproducible delivery | Implemented; listed checks passed | Separate application acceptance; see requirement ledger. |

The JSON tracker preserves requirement IDs, AC IDs, scope boundaries and dependency edges. The machine-readable [requirement ledger](../evidence/requirement-ledger.json) maps all **35 unchanged requirements** to source modules, actual named tests and report files. The [acceptance ledger](../evidence/acceptance-ledger.json) retains all **47 scenario IDs** without weakening or claiming closure of their full conditions. The original Given/When/Then text remains in the local ticket files.

## Actual verification

The full 76-test run passed. Subsequent affected runs are listed below; counts overlap and are not a combined suite total.

- `evidence/alias-boundary.xml`: 1 tests, 0 failures, 0 errors, 3.312 s.
- `evidence/final-boundaries.xml`: 29 tests, 0 failures, 0 errors, 105.123 s.
- `evidence/final-configuration-tests.xml`: 10 tests, 0 failures, 0 errors, 40.585 s.
- `evidence/final-intake-and-repair-tests.xml`: 22 tests, 0 failures, 0 errors, 77.124 s.
- `evidence/final-period-and-finance-tests.xml`: 22 tests, 0 failures, 0 errors, 79.376 s.
- `evidence/final-review-repairs.xml`: 5 tests, 0 failures, 0 errors, 17.123 s.
- `evidence/quarter-repair-tests.xml`: 16 tests, 0 failures, 0 errors, 51.798 s.
- `evidence/repair-tests.xml`: 40 tests, 0 failures, 0 errors, 152.474 s.
- `evidence/selected-universe-boundaries.xml`: 3 tests, 0 failures, 0 errors, 13.053 s.
- `evidence/tests.xml`: 76 tests, 0 failures, 0 errors, 334.421 s.
- `evidence/universe-and-recovery-tests.xml`: 27 tests, 0 failures, 0 errors, 102.225 s.

Chrome and Edge each passed native 100% and 200% zoom tasks, six consecutive citation opens, modal focus wrap/Escape/return, author confirmation/submission, separate supervisor acceptance, empty and transient-retry states, financial UI/cell inspection, axe checks and narrow reflow. Both browsers suppressed delayed evidence/brief fragments after an invalidation. Manual screen-reader tasks remain unverified.

The synthetic 15,000-document, five-distinct-user measurement recorded answer HTTP P95 1.946 s and search-only HTTP P95 1.555 s (five simultaneous requests per phase). This is engineering evidence, not the representative firm/final-visible operating gate.

Strict OpenAPI validation, JavaScript syntax, Python typechecking, fresh password/TLS setup and unchanged frozen artifact checks passed. Independent Standards and Spec review findings were repaired and followed up; see [code review](code-review.md) and [follow-up](review-follow-up.md).

## Held and deferred work

- The approved 20-U.S.-issuer/24-month corpus and independently sealed development/holdout sets were not supplied or fabricated. Two fictional seeds and a separate synthetic volume fixture exercise software behavior.
- No live feed, model, embedding endpoint, firm identity integration, firm-host encryption certification, staffed availability or real-provider cost observation is claimed.
- Manual screen-reader tasks, full WCAG 2.2 AA conformance, human semantic grading and independent application acceptance remain unverified.
- Observed EV-06/EV-07 broker exercises, formal historical receipt gates and Owner acceptance remain held; fixture scoring does not close them.

Optional exports, alerts, watchlists, transcripts, expanded forms, desktop packaging, live/paid endpoints, firm pilot deployment and release remain deferred or separately gated. No export was produced under a deferred feature. No external issue duplicates, paid services, external messages or deployments were created.

The exact receipts and source captures are unchanged. Historical intake HOLD/NOT_RUN statuses remain historical records; current engineering status is this ledger.

## Latest short-question repair

The reported `What changed?` empty-result bug is repaired under T01/T03. The latest full suite passed **107/107** cases; the affected run passed 29 cases. Chrome/Edge both passed the original short-question journey, exact evidence inspection, focus return and input preservation. Independent Standards/Spec reviews reported zero findings. Source rights, cutoff, metadata-only and synthesis-stop checks passed. See [repair evidence](short-question-repair.md). Earlier run counts above remain historical and must not be added together. Acceptance gates remain unchanged.

## Repeatable demo addendum

The additive demo implementation is complete: 84 fictional parent passage versions across 60 document versions and all seven supported types, plus 24 financial cells, for Alder, Alpine and the separate-scope Cedar account. Thirteen recipes have literal expected outcomes. Thirty saved workflow examples were created through real query, inspection, confirmation, submission and separate-author review actions. Administrative accounts retain their roles and have populated operations, fixture reports and audit views.

The current live HTTPS rehearsal passed **222 checks**, including **195 account/issuer/recipe cases across all 11 accounts**. Real Chrome/Edge verification passed **22/22 account/browser journeys**, with citation focus return, copied phrases, prepared links, scoped views, 320-pixel reflow and automated axe checks. The pre-demo backup comparison verified all 11 existing logins/roles/scopes, 19 existing brief revisions/states and four original passages; the new Cedar source grant is additive. A fresh encrypted demo backup remains in the protected runtime.

The earlier 121-case regression detected a proof-context CLI collision; all 13 affected control tests passed after its repair. After the subsequent database-startup/isolation repairs, the final full regression passed **124/124 cases**, with zero failures or errors. The original failed and interrupted receipts are retained rather than relabeled. Exact traceability is in [the demo evidence summary](../evidence/demo/summary.json) and [per-case receipts](../evidence/demo/case-receipts.json). Both final independent review axes have zero remaining findings. See [review and repairs](demo-review.md).

The initial intermittent 503 observation was later reproduced as a live outage window. Safe diagnostics captured a database `OperationalError`; controlled real-TLS handshake faults reproduced both the failed startup and its ability to freeze unrelated requests. Startup is now bounded and retried once before any transaction begins; synchronous authentication and mandatory denial auditing run outside the event loop. All three public failure/isolation regressions passed, preserving the genuine 403 denial and preventing action replay. The repaired live preflight and browser runs passed. The historical observation is retained, and [the repair record](../evidence/demo/database-reliability-repair.json) documents the later evidence and fix. Sustained database failure still fails closed; no universal availability or Windows-host certification is claimed.

Use [the recording runbook](demo-runbook.md), prepare a new rehearsal when examples are consumed, and rerun preflight before recording. Original requirement statements, acceptance criteria, frozen source captures and receipts remain unchanged. Local demo readiness does not close independent application acceptance, human accessibility, firm operating or release gates.

## Latest semantic-search completion

Local meaning-aware retrieval, predictions in both fields and same-login follow-ups are implemented and reviewed. Final regression: **151 passed**; final all-user Chrome/Edge search journeys: **22/22**; verified HTTPS demo preflight: **222 passed across 11 users**. Original acceptance/release gates and deferred obligations remain unchanged. The synthetic search-only target miss is retained. See [complete evidence and remaining limits](semantic-search-completion.md).
