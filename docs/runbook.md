# Local operation and verification

> The `scripts/dev.py` commands in this runbook administer the selected Windows demo runtime.
> For an operator deployment, use [DEPLOYMENT.md](../DEPLOYMENT.md), including its Compose backup, restore and account commands.
> Use the configuration for the intended instance. The demo driver must not administer a container database.

Run the commands from the project directory. `scripts/dev.py` uses the private runtime selected during setup; all optional driver flags precede its command. The driver deliberately targets Windows. Other hosts can install `requirements-lock.txt` in a Python 3.14 virtual environment, create a dedicated PostgreSQL 16 database/role with TLS, and set `FILINGLENS_DSN`, `FILINGLENS_HOME`, `FILINGLENS_SCHEMA`, and `FILINGLENS_WORKER_ENABLED=1` before `python -m filinglens init`, ingesting `fixtures/Q2.json`, and starting `uvicorn filinglens.app:create_app --factory --no-access-log` with TLS on loopback. Do not point tests or setup at a shared firm's production database.

## Runtime boundary

The private runtime contains database storage, local keys, account credentials, a protected environment file and the independent encrypted append-only control ledger. They are deliberately excluded from source delivery. The local Windows setup removes inherited directory permissions and grants access to the current user and SYSTEM. Database payloads, query/revision snapshots and backups use authenticated encryption. The database uses SCRAM passwords and TLS verify-full. Catalog identifiers/timestamps and access patterns remain metadata; full-host disk encryption, remote key custody and firm IAM certification remain unverified.

Use generated application account passwords only in private files when invoking authenticated administrative CLI operations. `--password-file` is a file containing that one actor's password, not the entire account JSON. Do not put passwords in command-line arguments or check them into source control.

## Selected issuer universe

The two development issuers are seed data, not a certified 20-issuer/24-month corpus. Compliance can load the selected universe with `python scripts/dev.py cli import-universe --actor compliance --password-file PRIVATE_FILE --file UNIVERSE.json`. The strict manifest replaces the selected universe and contains `issuers` (`issuer_id`, ten-digit `cik`, `legal_name`), dated `aliases` (`issuer_id`, `alias`, `effective_from`, nullable `effective_until`), and `grants` mapping existing analyst/supervisor IDs to entitled issuer-ID arrays. Supply an explicitly dated CIK alias for each issuer. Conflicting identities, overlapping changed aliases, more than 20 selected issuers, and grants to operational roles are rejected. Historical registry entries remain for provenance; they do not consume the selected-universe limit. Grants must refer to selected issuers. Omitted actors lose retired-universe grants. Only currently entitled issuers appear in the browser selector. The approved configuration is durable outside the database backup and replays before reopening. This does not substitute fictional fixtures for the required approved corpus or firm identity integration.

## Source jobs and controls

`python scripts/dev.py cli ingest --file fixtures/Q2.json` is idempotent for identical source bytes and identity. Changed bytes under an existing identity fail; corrections require a new version with explicit lineage. `enqueue --file JOB.json` accepts a source ID and recorded HTTP response sequence; the scheduled worker uses an authenticated loopback HTTP simulator, never a live vendor. Source sends share PostgreSQL pacing across workers. `work --at UTC_INSTANT` is the reproducible manual replay seam; ordinary application operation uses its actual UTC clock.

`replay --file CONFIG.json` selects structured local output/delay/token/cost fixtures. It is an administrative testing command, with no product fixture/race injection controls. Its strict schema is `ReplayConfiguration` in `filinglens/contracts.py`; fictional ledger amounts remain explicitly `fixture` mode. Keep replay configuration out of live contexts.

Compliance uses `policy --actor compliance --password-file PRIVATE_FILE --file POLICY.json`. The policy file has `source_id` and a `changes` object containing explicit `metadata`, `excerpt`, `index`, `retain`, `model`, `embed`, `revoked`, `isolated`, and `hold` booleans. Current policy is checked on every read and idempotent replay. External control events commit durably before the database acknowledgment; an interrupted external/database sequence fences serving until recovery reconciles it. Rights cannot be granted through operator controls.

Operators use `cleanup --actor operator --password-file PRIVATE_FILE --at UTC_INSTANT`. The local demonstration schedule expires unreferenced queries at 30 days and operational audit at 90 days, purges nonretained content and derived copies, and preserves restricted held bytes. Holds do not grant display rights. The firm-approved records schedule and physical backup destruction/key retirement remain external acceptance obligations. `remove-account` invalidates an actor's existing sessions. `record-incident` takes `source_ids`, `surfaces` and `scope_unknown`; unknown scope fences all configured sources. The browser Operations view exposes queue health, eligible retries and the durable synthesis stop.

## Backup, recovery and restoration

```powershell
python scripts/dev.py cli backup --actor operator --password-file C:\Private\operator.txt --file C:\Private\snapshot.enc
python scripts/dev.py cli restore --actor operator --password-file C:\Private\operator.txt --file C:\Private\snapshot.enc
```

Backups exclude keys and the independent control ledger. Preserve both separately under the same private operational boundary. Never remove or truncate that ledger. Restore enters maintenance, loads only the configured application schema, rebuilds the catalog, replays post-checkpoint rights/account/source/incident/charge/retention events, verifies content digests and known charges, and reopens only after reconciliation. A failed restore keeps `maintenance.flag` in place. Resolve the cause and rerun a valid restore; deleting the flag is not a recovery procedure. Snapshots outside the 24-hour loss window and operations exceeding four hours are rejected. Observed local rehearsal times do not certify a firm's backup system or staffed RPO/RTO.

Unknown provider reservations remain held. A crash must not silently refund an attempted call. This local build has no live provider reconciliation integration; an unresolved reservation blocks automatic restore and must be resolved against trustworthy attempt evidence before broader use.

Synthesis restoration is a separate gate from database restore. `proof-context` supplies the current incident/version/artifact/policy binding; `proof-import --file RECEIPTS.json` verifies five signed, fresh evidence categories and evidence-file hashes. The Owner selects those references in Operations. Local signing fixtures test gate mechanics only. They are not firm approval signatures or historical compilation receipts. Real incident regression evidence and firm key custody remain required for firm acceptance.

## Evaluation and browser reproduction

`evaluate --file REPORT_INPUT.json` scores EV-06, EV-07 or AC-035 input records; `eval-run --file MANIFEST.json` runs frozen development HTTP cases. Input examples and literal expected outputs are exercised in `tests/test_evaluations.py`. Reports retain denominator, missingness, raw ratings/adjudication, critical-error effects and metric attainment separately from report completeness. Fixture success never establishes model quality, broker benefit or pilot improvement. The sealed holdout and observed pilot exercises must be supplied independently.

After starting the HTTPS application:

```powershell
.runtime\venv\Scripts\python.exe tests/browser_journeys.py --url https://127.0.0.1:8843 --credentials .runtime/data/credentials.json --profiles .runtime/browser-profiles
.runtime\venv\Scripts\python.exe -m mypy filinglens --ignore-missing-imports
node --check static/desk.js
```

When using a custom runtime, substitute its path. The browser script uses installed Chrome and Edge, isolated profiles, native 100%/200% zoom, keyboard/dialog/review tasks, empty and transient-failure states, axe checks and 320 CSS-pixel reflow. Headless automation ignores only the local certificate trust exception. Manual screen-reader tasks and full WCAG conformance remain unverified. The delivered axe code and licenses are test-only assets.

Load measurement should use a fresh separate runtime/schema: initialize its local accounts, then run `scripts/measure_operating.py` with its protected environment. It adds 15,000 explicitly fictional documents, uses five distinct actors and records HTTP completion latency. It must not be mistaken for final-visible browser latency, representative firm content, staffed availability or real spend evidence.

## Delivery and authority

Exports, alerts, watchlists, transcripts, desktop distribution, additional forms and paid inference remain outside the implemented scope. The separate deployment profile supports operator-selected hosting and optional identity federation. Each operator validates their chosen integrations and go-live evidence. The accepted baseline is owner-locked v0.4.2 requirements with v0.4.3 approval mapping. The scoped fidelity review and effective implementation refinements preserve all 35 requirements and 47 acceptance scenario IDs. Run `scripts/verify_frozen.py` to recheck the seven unchanged frozen artifacts. The source capture and original receipts are never rewritten by setup, tests or packaging.
