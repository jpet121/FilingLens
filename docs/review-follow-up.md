# Independent review follow-up

The same two independent reviewers checked the repairs after the original fresh parallel review. Their axes remain separate. They performed read-only checks and did not edit files or rerun the full suite.

## Standards

The reviewer confirmed the original four findings and the lineage duplication heuristic were repaired. The alternate direct-Uvicorn startup in the runbook was also corrected to include `--no-access-log`.

One added configuration boundary was found: a nullable alias end used a truthiness check, permitting an empty string. It now validates every non-null value. A public CLI regression rejects the bad manifest before the issuer becomes visible. Final reviewer confirmation: “Alias boundary closed. `UniverseAlias.interval()` now validates every non-null end value, rejecting `""`.” `evidence/alias-boundary.xml` records the passing check.

**Standards result:** all five documented findings and one heuristic closed. No remaining documented breach identified in the reviewed repairs.

## Spec

The reviewer confirmed stale callbacks and unrelated financial units were repaired. The wider-request repair exposed another explicit-period boundary: Q3 could still receive a Q2 comparison. Requested quarters and YTD/other unsupported period forms now produce abstention and a gap before the Q2 calculation. Q1, Q3, Q5, ordinal/hyphenated quarters and YTD are covered by final financial checks. Unknown numeric request scope is conservatively withheld.

The new universe importer initially counted retained development registry entries against the twenty selected issuers. It now replaces the selected universe, retains historical records separately, limits the selection to twenty, restricts grants to selected identities and removes retired grants. Final reviewer confirmation: “Confirmed closed. The cap now applies to the replacement selection, historical issuers no longer consume it, and grants exclude retired issuers.” The public twenty-issuer fixture checks that retired F1 evidence is denied. It is configuration evidence, not a fabricated approved twenty-company corpus.

**Spec result:** all three original findings, the period follow-up and selected-universe follow-up closed. No remaining defect identified in these repairs. No scope creep identified.

## Additional engineering checks

An actual mid-ingestion filesystem failure interrupted correction persistence after lineage work but before commit. The public query retained the prior complete state. Two concurrent redeliveries then returned the same version and committed once. That check exposed a missing version binding in the ingestion audit trace; the trace now records the immutable source-version ID. The failing assertion and passing rerun are retained.

All six allowlisted filing/amendment forms, invalid form/accession intake and capture-only availability immediately before/at capture were exercised through public CLI/HTTP boundaries. The initial unknown-passage assertion expected 404; the implemented concealment contract intentionally returns generic 403. The test was corrected to require 403 and absence from search. That historical test-oracle failure is preserved under `evidence/history`; no application authorization was weakened to make it pass.

Final receipts are indexed in `evidence/verification-summary.json`. Historical red runs and failed browser/test-oracle observations are evidence of found/repaired problems, rather than current pass records. No independent human, live-service, host or application-acceptance receipt was invented.
