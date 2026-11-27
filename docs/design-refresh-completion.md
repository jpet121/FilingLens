# Design refresh completion ledger

The approved charcoal/gold design is implemented in the actual local FilingLens application across sign-in, research, answer/source results, the light evidence drawer, briefs, review queue, operations, evaluations, audit and the demo guide. System fonts and tabular numerals work locally; no external font, installer, paid service, new platform or proprietary branding was introduced. Python and all backend financial/authentication/rights/gate rules remain unchanged.

The installed to-tickets → implement workflow reused approved T10/T11 and applicable completed feature tickets. TDD and independent Standards/Spec code review were applied at the already approved HTTP/CLI/browser seams. The latest explicit design instruction authorizes the visual update; original XML, IR, source capture, receipts, 35 requirements and 47 acceptance scenarios are preserved. No discovery, prototyping, baseline acceptance or compilation was restarted.

| Current check | Actual result |
|---|---|
| Full regression suite | 151 passed, zero failures/errors |
| New visual/accessibility journeys | 22/22; all 11 accounts in Chrome/Edge |
| Exact demo issuer/account journeys | 36/36; 150/150 positive Answered results; 30 extra Reset guards |
| Search/prediction/context regression | 22/22 |
| Original guide/source-type/workflow regression | 22/22 |
| Native keyboard/review/retry/citations/financial cells | 4/4 Chrome/Edge at actual 100% and 200% zoom |
| Sticky-header geometry repair | 4/4; entire result starts below the header |
| Isolated operator/Owner restoration UI | 2/2; pause persists; missing receipts block restoration; main app never paused |
| Stale source and brief projections | 2/2 suppressed |
| Session-init / action-script Sign out regressions | 4/4 each |
| Typechecking / JavaScript syntax | 29 application files passed / passed |
| Frozen / supplied artifact identities | 7 / 5 unchanged |
| Independent review | Standards 0; Spec 0 remaining findings |

These suites overlap; counts must not be added together. Per-account observations, exact questions, source identities/financial operands, automated accessibility scans, screenshots, commands and source identities are under `evidence/design-refresh`. The [machine verification](../evidence/design-refresh/verification.json) and [requirement/AC traceability](../evidence/design-refresh/traceability.json) identify their scope. The complete account matrices exercised the visual refresh; the later scroll-only repair was separately verified by four complete focused visual journeys and the final native suite. Subsequent changes are test/evidence only.

## Repairs and retained intermediate results

The original light canvas and missing answer/source regions produced real red browser cases. Implementation passed those checks. A visual inspection then found result cards at 46.359px behind the 80px sticky header; the containing-card scroll repair put them at 100.359px, with four passing browser journeys. The light reader retains modal focus trapping, Escape and focus return.

An early guide assertion was corrected to wait for full navigation and actual style/recipe state. The first two native suites each recorded 3/4, in different Chrome variants. The default short correctness wait was aligned with the accepted 15-second HTTP budget, and immediate Escape/focus booleans were replaced with checks awaiting the same required closure/focus outcome. The complete synchronized native rerun passed 4/4; the exact cause of the earlier intermittent blank frame is not claimed. The isolated operational harness had an initial environment-merge error, then incorrect assumptions about the displayed pause reason and expected control-change invalidation. Its final check uses the actual pause response and refreshes to verify durable state. Both browsers then passed the Owner form and no-evidence gate checks. No application security/fence rule or acceptance threshold was weakened. All failures and diagnostic iterations are retained and are not passing gates. [Independent review and repair record](design-refresh-review.md).

## Reproduce and readiness

Use [setup/run instructions](../README.md) and the existing credentials. Refresh https://127.0.0.1:8843 to load the new assets. The original demo labels, questions, cutoff, selections and expected results are unchanged; use [the same short script](semantic-demo-script.md). Browser reproduction commands: `tests/browser_design.py --runtime PRIVATE_RUNTIME --output evidence/design-refresh/ui-results.json`, `tests/browser_demo_script.py --runtime PRIVATE_RUNTIME --output evidence/design-refresh/exact-demo-reproduction.json`, and the named existing drivers with `--output` as recorded. The isolated operational test requires a fresh `--private-home PRIVATE_TEST_HOME`, and never touches the main control state. Locked dependencies and installed Chrome/Edge are reused; skills are not reinstalled.

**Local visual implementation, functional rehearsal and review are complete. Application acceptance and release remain held.** No representative performance or new model-quality result is claimed. Manual assistive-technology/full WCAG, independent corpus/human/pilot, representative operating/host and firm approval obligations remain unchanged. The historical 2.095-second search-only observation and limited 1.706-second warmed repeat remain documented in the prior ledger. Paid/live providers, exports and other deferred milestones remain outside scope. Test runs created ordinary new rehearsal history/briefs; existing accounts, source rights, corpus and unrelated user work were preserved. Owned isolated test servers were stopped; the main application remains running.
