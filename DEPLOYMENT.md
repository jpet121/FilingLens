# Deploy your own FilingLens instance

Each operator chooses the host, database, identity service and permitted sources.
The repository does not require a particular organization or paid service.
The [MIT license](LICENSE) permits use, modification and redistribution under its terms.
Dependency and source-content terms remain separate.

The deployment profile starts without demo accounts, documents or source rights.
The [Windows demo](START_HERE.md) remains a separate way to try the existing recording script.

## Choose a host

The container package targets Linux with Docker Engine and Docker Compose v2.
It uses a pinned Python image, a non-root application user and a read-only root filesystem.
The database can run on your infrastructure or a service you choose.
The package does not purchase hosting or deploy to an external account.

The same Python application can run directly on Windows or Linux.
Use Python 3.14 and `requirements-lock.txt` for a direct installation.
The container workflow tests its own disposable Linux configuration.
The local Windows tests and browser evidence are listed in [VERIFICATION.md](VERIFICATION.md).

## Prepare the database and private files

Use PostgreSQL 16 with TLS and a dedicated database for this instance.
Give the application role access to its schema and permission to initialize it.
Do not use a superuser or a role with database-creation or role-creation privileges.
The application requires `sslmode=verify-full` and an explicit database CA file.

1. Open a terminal in the repository's `deploy` directory.
2. Copy `environment.example` to `.env`.
3. Set `FILINGLENS_PUBLIC_URL` to your HTTPS origin.
4. Set the bind address and host port for your network.
   Use a distinct `COMPOSE_PROJECT_NAME` for each instance on the same Docker host.
5. Create a private directory for the files below.
6. Restrict that directory to the host operator.
7. Place only the application secrets in that directory.

| File under `deploy/private` | Content |
| --- | --- |
| `database_dsn` | The application database connection string |
| `database-ca.crt` | The CA certificate used to verify PostgreSQL |
| `app.crt` | The HTTPS certificate and its necessary chain |
| `app.key` | The matching private HTTPS key |
| `app-ca.crt` | The CA certificate used by the local health check |
| `session-key` | A random string of at least 32 characters |
| `oidc-client-secret` | Your OIDC client secret, or an empty file for local sign-in |

Compose mounts these files read-only. Do not put their contents in `.env`, source control or public logs.
The default bind address is loopback. Set an external bind address only after configuring your network controls.
The HTTPS origin must match the certificate and the address used by browsers.
The application normalizes an explicit default port of 443.

Example `database_dsn` content:

```text
host=YOUR_DATABASE_HOST port=5432 dbname=filinglens user=filinglens_app password=YOUR_PRIVATE_PASSWORD sslmode=verify-full sslrootcert=/run/secrets/database_ca
```

Replace every placeholder in your private file.
For a direct installation, use a CA path that exists on that host.
Set `FILINGLENS_DSN_FILE` to the private connection file.
Do not set `FILINGLENS_DSN` at the same time.

The parent secret directory must remain private on the host.
Container bind-mounted files must be readable by UID 10001.
Compose file secrets do not implement every ownership option on all hosts.
The provided container check exercises actual file access on Linux.

## Configure accounts and the issuer universe

1. Create `private/operator` inside the private directory.
2. Copy `operator.example.json` to `private/operator/bootstrap.json`.
3. Replace the example issuer, CIK, dated aliases and grants.
4. Replace the account names and source IDs as needed.
5. Create a separate strong password file for each listed account.
6. Set each password file path to its path inside `/configuration`.

Passwords must contain 16–256 characters. Use independently generated random passwords.
The example contains five distinct roles so the complete workflow can be exercised.
The selected universe supports up to twenty issuers.
Roles do not grant source rights. New source policies deny every permission until explicitly configured.

The bootstrap service mounts the account configuration only for operator commands.
The running application does not mount those plaintext account password files.
Keep the files private for later administration, or store them in your chosen secret manager.

## Build, initialize and start

Run these commands from `deploy`:

```sh
docker compose build
docker compose --profile setup run --rm storage-init
docker compose --profile setup run --rm bootstrap init --file /configuration/bootstrap.json
docker compose up -d app
docker compose exec -T app python -m filinglens.serve health
```

The storage step changes ownership of the new application volume, then exits.
The long-running application uses UID 10001 with no Linux capabilities.
Initialization refuses a populated application database. It does not overwrite an existing deployment.
It creates no default passwords, demo sources or local approval-signing key.

Open your configured HTTPS origin. Use one of your configured accounts.
An empty source collection returns `503` from `/health/ready` while `/health/live` remains available.
Add permitted source content before expecting research answers.
Do not use `docker compose down --volumes` on a deployment you need to preserve.

## Choose local or federated sign-in

Local sign-in uses the provisioned accounts and password files.
The deployment profile applies durable account and peer limits to failed sign-ins.
The account limit is five failures per five-minute window. The peer limit is twenty.
The next attempt returns `429` with `Retry-After`. Limits survive application restarts.

For OIDC:

1. Register FilingLens with your chosen OpenID Connect provider.
2. Register `YOUR_HTTPS_ORIGIN/auth/callback` as the exact redirect URI.
3. Set `FILINGLENS_AUTH=oidc` in `.env`.
4. Set `FILINGLENS_OIDC_ISSUER` to the provider's exact HTTPS issuer.
5. Set `FILINGLENS_OIDC_CLIENT_ID` to your registered client ID.
6. Put the client secret in the private `oidc-client-secret` file.
7. Add `oidc_issuer` and `oidc_subject` to each applicable account record.
8. Apply the account configuration before enabling sign-in.

Use the provider's immutable subject, rather than an email address.
An issuer/subject pair can map to only one local account.
Provider role claims do not grant FilingLens roles or source access.
Unmapped identities are denied. Password sign-in is disabled when OIDC is selected.

For later account changes, create a file containing an `accounts` array:

```sh
docker compose --profile setup run --rm bootstrap accounts --file /configuration/account-changes.json
docker compose up -d --force-recreate app
```

Account changes require a fresh application sign-in.
For removal, put `{"actor_id":"ACCOUNT_TO_DISABLE","active":false}` in `private/operator/remove-account.json`.
Use the operator account for this command:

```sh
docker compose --profile setup run --rm --entrypoint python bootstrap -m filinglens remove-account --actor ops --password-file /configuration/ops.password --file /configuration/remove-account.json
```
New account events survive restoration from an older database snapshot.
Restoration invalidates application sessions and pending OIDC callbacks.

OIDC uses Authlib for authorization-code, PKCE and ID-token validation.
State is encrypted in PostgreSQL and consumed once. The temporary browser marker lasts five minutes.
The application does not retain provider tokens or request offline access.
Application sign-out ends the FilingLens session. It does not claim to terminate every provider session.
Enforce MFA and lifecycle policy in your chosen identity service.
If your provider uses a private CA, mount its CA file.
Set `FILINGLENS_OIDC_CA_FILE` to that mounted file.

## Connect your own sources

Use the existing strict `SourceRecord` JSON contract in `filinglens/contracts.py`.
It supports the accepted filing forms, news, timestamps, lineage, exact locators and source rights.
An adapter that you choose can capture documents and submit those records through the administrative CLI.
There is no unapproved web crawler or automatically licensed news connector.

1. Verify your right to retain, index, display, embed and process each source.
2. Configure its separate permissions with the Compliance account.
3. Create a source record with its exact capture, availability evidence and lineage.
4. Import that record through the trusted administrative host.
5. Inspect the resulting evidence with an entitled research account.

Example commands for files placed in the private operator directory:

```sh
docker compose --profile setup run --rm --entrypoint python bootstrap -m filinglens policy --actor policy --password-file /configuration/policy.password --file /configuration/source-policy.json
docker compose --profile setup run --rm --entrypoint python bootstrap -m filinglens ingest --file /configuration/source-record.json
```

The current intake mode is a recorded capture or an explicitly synthetic test record.
A record does not become live merely because an adapter fetched it recently.
Configure your adapter's schedule.
Verify freshness on your intended host.
The deployment profile disables the built-in HTTP replay worker and demo preparation commands.
No live supplier contract or external inference provider is bundled.

The local MiniLM model supports meaning-aware retrieval without transmitting questions or source text.
Narrative synthesis remains bounded to supported source records.
The financial extractor supports the documented consolidated Q2 USD tables.
Unsupported questions or layouts can produce gaps or abstention.
Expand those capabilities only with their corresponding validation cases.

## Operate and recover

Use `/health/live` for process liveness and `/health/ready` for basic serving readiness.
Readiness requires a synchronized control ledger and retained, indexed source content under an eligible policy.
It becomes unavailable during maintenance or a dependency failure.
Neither health endpoint establishes business acceptance or source completeness.

The server uses direct TLS and does not trust forwarded headers.
If you add a reverse proxy, preserve HTTPS to the application and the canonical Host header.
Configure network request timeouts, monitoring and access restrictions for your own host.
The application bounds request bodies and concurrency. These controls do not replace your network controls.

Use these deployment commands from `deploy`, with the `.env` for the intended instance.
Replace the sample actor and password file if your operator has a different name.
Choose an unused backup filename:

```sh
docker compose --profile setup run --rm --entrypoint python bootstrap -m filinglens backup --actor ops --password-file /configuration/ops.password --file /var/lib/filinglens/backup-001.enc
docker compose cp app:/var/lib/filinglens/backup-001.enc YOUR_PRIVATE_BACKUP_DIRECTORY/backup-001.enc
```

The application volume is writable. The root filesystem and operator configuration mount remain read-only.
To restore, place a trusted encrypted snapshot at `private/operator/restore.enc` on the host.
Make that encrypted file readable by the bootstrap user.
Run the restore command:

```sh
docker compose --profile setup run --rm --entrypoint python bootstrap -m filinglens restore --actor ops --password-file /configuration/ops.password --file /configuration/restore.enc
```

Restore invalidates sessions and replays the independent control ledger before reopening.
Post-backup account removals must remain effective. Failed reconciliation keeps serving fenced.
The older `scripts/dev.py cli` examples in [the runbook](docs/runbook.md) target the Windows demo runtime.
Do not use that driver to administer a container deployment.
Store encrypted backups separately from the encryption key and external control ledger.
Keep approval-signing keys outside the application runtime.
For signed synthesis-restoration approvals, obtain the custodian's Ed25519 public verification key.
Place only its public PEM file at the expected runtime path:

```sh
docker compose cp YOUR_APPROVED_PUBLIC_KEY_FILE app:/var/lib/filinglens/approval-public.key
docker compose --profile setup run --rm --entrypoint python bootstrap -m filinglens proof-context --actor ops --password-file /configuration/ops.password
docker compose --profile setup run --rm --entrypoint python bootstrap -m filinglens proof-import --actor ops --password-file /configuration/ops.password --file /configuration/signed-receipts.json
```

The verification file must be readable by UID 10001. Never copy the private signing key into this runtime.
The Owner still selects the required current evidence in Operations.
Missing, stale or incorrectly bound receipts keep restoration blocked.
Never remove a maintenance flag or truncate the control ledger to force recovery.

Before updating, back up the instance.
Verify the new source version in a staging configuration.
Keep the previous image and compatible data backup for rollback.
Use the original schema only after testing that version's recovery and data compatibility.
The application currently uses one schema-wide transaction lock and one serving process.
Measure your intended workload before increasing its scale.

## Run directly without containers

Set the same deployment settings, with paths valid on your host:
Use a dedicated runtime directory outside the source tree.
That private directory must not contain the source checkout.

```text
FILINGLENS_MODE=production
FILINGLENS_HOME=ABSOLUTE_PRIVATE_RUNTIME_DIRECTORY
FILINGLENS_DSN_FILE=ABSOLUTE_PRIVATE_CONNECTION_FILE
FILINGLENS_PUBLIC_URL=https://YOUR_HOST:8443
FILINGLENS_TLS_CERT_FILE=ABSOLUTE_CERTIFICATE_FILE
FILINGLENS_TLS_KEY_FILE=ABSOLUTE_PRIVATE_KEY_FILE
FILINGLENS_APP_CA_FILE=ABSOLUTE_CA_FILE
FILINGLENS_WORKER_ENABLED=0
FILINGLENS_SEMANTIC_MODEL=ABSOLUTE_VERIFIED_MODEL_DIRECTORY
```

Install the locked requirements in a private Python 3.14 environment.
Prepare the pinned model with `python scripts/model_setup.py --model-dir YOUR_MODEL_DIRECTORY`.
Use host paths in your account manifest.
Run `python -m filinglens.deploy init --file YOUR_PRIVATE_MANIFEST` once.
Run `python -m filinglens.serve --host 127.0.0.1` to start direct TLS serving.
Use `0.0.0.0` only when your host's network policy permits external access.

## Complete your go-live checks

The repository supplies deployable code and reproducible engineering checks.
Each operator verifies the selected data, rights, identity tenant, certificates, backup custody and workload.
The original corpus, human/accessibility, evaluation and operating thresholds remain in the requirements.
Use [the readiness checklist](docs/readiness.md) and retain actual observations.
Do not substitute repository tests for your organization's acceptance decision.
