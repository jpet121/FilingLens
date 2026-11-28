# Verification

## Current deployment engineering

The complete regression passed **170/170**. The later current profile suite passed **21/21**.
Those batches overlap in nineteen cases and cover **172 distinct automated cases**.
This is not a single 172-case batch.

The exact recording script passed **36/36 journeys** with **150 positive answers**.
Visual and semantic account suites each passed **22/22**.
Real HTTPS OIDC protocol fixtures passed **12/12** Chrome/Edge role journeys.
The final controlled native keyboard/zoom suite passed **4/4**.
Delayed source-order and stale-access checks each passed **2/2**.
The hosted Linux Compose check passed **7/7**, including backup, restore and post-backup account removal.

Read [the deployment completion ledger](docs/deployment-completion.md) for current scope and retained failures.
[Machine results](evidence/deployment/verification.json) distinguish current results from the earlier design evidence below.
The deployment profile and its own administrative commands are in [DEPLOYMENT.md](DEPLOYMENT.md).

To reproduce the new profile cases after local database setup:

```powershell
python scripts/dev.py test tests/test_deployment.py
python scripts/audit_dependencies.py --output evidence/deployment/dependencies-new.json
```

The demo test driver explicitly disables its scheduled worker.
Clock-controlled source tests must use that configuration.
The dependency check reports public release advisories, not a security certification.

The production image and Compose check run in the repository's Deployment checks workflow.
The operator bootstrap, direct TLS, policy denial, real answer, restart and recovery use actual containers and PostgreSQL.
The OIDC browser fixture represents a protocol test provider, not a real tenant approval.

## Retained design-build evidence

The following results were observed on Windows on November 27, 2026.
They test the fictional local corpus, not a live provider or firm deployment.

| Check | Observed result | Receipt |
| --- | --- | --- |
| Full regression with real PostgreSQL | 151 passed, zero failures or errors | [JUnit](evidence/design-refresh/full-suite.xml) |
| Exact Chrome/Edge demo | 36 journeys, 150 positive answers, 30 extra Reset checks | [Demo results](evidence/design-refresh/exact-demo.json) |
| Visual checks across eleven accounts | 22 passed | [Visual results](evidence/design-refresh/ui-results.json) |
| Semantic search browser regression | 22 passed | [Search results](evidence/design-refresh/semantic/results.json) |
| Guide and workflow browser regression | 22 passed | [Guide results](evidence/design-refresh/demo/results.json) |
| Native keyboard, zoom and review | 4 passed | [Native results](evidence/design-refresh/native-synchronized/browser-results.json) |
| Separate operational stop/restoration checks | 2 passed, main demo was not paused | [Control results](evidence/design-refresh/operational-gate-final.json) |
| Type checking | 29 application files passed | [Summary](evidence/design-refresh/verification.json) |
| Independent design code review | Standards 0, Spec 0 remaining findings | [Review](docs/design-refresh-review.md) |
| Frozen artifact identities | Seven unchanged | [Manifest](specs/frozen-sha256.json) |

The reviewed runtime artifact is `sha256:3f571327bb2a6d4951abb9f7bd78a073137e8fb6af2fc02bc24d324905b89385`.
The publication adds documentation and repository checks without changing that application source.
Read [the design completion ledger](docs/design-refresh-completion.md) for all targeted checks and limits.

## Reproduce the checks

Complete [setup](START_HERE.md) first. Use the private local database, never a shared firm's database.

```powershell
python scripts/verify_frozen.py
python scripts/dev.py test
.runtime/venv/Scripts/python.exe -m mypy filinglens --ignore-missing-imports
node --check static/desk.js
node --check static/demo-guide.js
```

The test driver writes its new JUnit report to `evidence/tests.xml`.
Keep that report separate from the retained design receipts when comparing runs.

Start the application before running browser checks:

```powershell
.runtime/venv/Scripts/python.exe tests/browser_journeys.py --url https://127.0.0.1:8843 --credentials .runtime/data/credentials.json --profiles .runtime/browser-profiles
```

Use your selected runtime path if it differs from `.runtime`.
The [runbook](docs/runbook.md) describes the browser scope and remaining manual accessibility work.
The [exact rehearsal record](docs/demo-script-rehearsal.md) links the recording checks and observed values.

## Failures and repairs

Earlier failures remain in the evidence directory.
They include result positioning under the header, browser synchronization and operational test expectations.
The final receipts identify the passing reruns. Earlier failed runs are not passing gates.
[The review record](docs/design-refresh-review.md) explains each repair and its limits.

The retained search P95 observation was 2.095 seconds against a two-second target.
A warmed repeat measured 1.706 seconds. These samples do not establish representative performance.
The [semantic completion ledger](docs/semantic-search-completion.md) preserves both observations.

## GitHub checks

The Source checks workflow checks frozen identities, source syntax and public documentation without private credentials.
Its result is separate from the retained full regression and browser evidence above.
It does not run the application, certify its security or close acceptance gates.
The [Actions page](https://github.com/jpet121/FilingLens/actions) shows actual hosted results.

## Remaining acceptance work

Manual screen-reader review and full accessibility conformance remain unverified.
The approved corpus, sealed holdout, human exercises, firm security and representative operating evidence remain required.
Read [the readiness record](docs/readiness.md) before considering a pilot or deployment.
Source publication does not close those gates.
