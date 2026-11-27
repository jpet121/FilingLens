# Reading the rehearsal evidence

Current final-asset evidence:

- `results.json` combines the complete `final-chrome.json` and `final-edge.json` partitions: 36 journeys, 150 positive Answered queries, 30 additional Reset probes and 36 successful Sign out responses. No case was retried or omitted from those partitions.
- `semantic-regression.txt` and `semantic-regression-browser/results.json` record the separate final 22-case search regression. The Chrome/Edge and narrow PNGs in that directory were captured by that run.
- `session-ready-after-loading-guard.json` and `action-script-green.json` each record four passing focused cases on the final asset. Their independent before-fix receipts are `session-ready-before-fix.json` and `action-script-red.json`.
- `summary.json`, `traceability.json`, `runtime-asset.json`, `typecheck.txt`, `frozen.txt` and `input-identities.txt` identify scope, requirement links, the actual served JavaScript, static checks and unchanged input identities.

Earlier full runs are retained as `before-signout-fix.json` (30/36) and `after-csrf-fix-before-loading-guard.json` (35/36). Neither is a passing final gate. `strengthened-smoke.json` records an overly specific harness expectation for the extra Reset probe; `strengthened-smoke-final.json` tests the actual no-inheritance contract. The two early `session-ready-red*.json` wait-helper failures did not exercise the application defect and are not counted as red application evidence. `first-run.json` and the other smoke/focused results overlap the full runs; do not add their counts together.

`semantic-regression-after-csrf-fix/results.json` and its adjacent text receipt record the intermediate 22-case regression before the action-script guard. The other JSON snapshots carried into both copied browser directories (`first-all-users.json`, `concurrent-regression-run.json`, `selected-actors.json`, `smoke.json`) came from the pre-existing historical browser-evidence directory. They are retained historical artifacts, not new final-asset runs. Their original copies remain unchanged under `evidence/semantic-search/browser`.

These are local engineering/demo observations. Original application acceptance, representative operating, human/accessibility and release gates remain separate.
