# Configurable deployment engineering complete

FilingLens now supplies a reusable operator deployment profile and an MIT project license.
Each operator chooses the infrastructure, database, identity service, source rights and acceptance process.
No organization-specific account or service is required from the repository owner.
Start with [DEPLOYMENT.md](../DEPLOYMENT.md).

## Implemented and verified

- Clean operator bootstrap, explicit roles/issuer grants and source policies that deny rights by default.
- A private runtime outside the source tree, verified PostgreSQL TLS and a dedicated unprivileged database role.
- Direct HTTPS, canonical host checks, bounded requests, durable sign-in limits and global security headers.
- Optional OIDC code flow with PKCE, nonce, issuer, audience, signature and expiry validation.
- Explicit issuer/subject mapping with no provider-role escalation or automatic account creation.
- Non-root container serving, a read-only root filesystem, file secrets and a separate bootstrap service.
- Real deployment backup, restore and account-removal commands, exercised in the hosted Compose check.
- Session invalidation on deployment restore and preservation of post-backup account changes/removals.
- Current source-reader cancellation and a guard against delayed responses reopening a dismissed reader.
- Cross-platform UTF-8 password and JSON-file handling, with a Windows regression.

## Actual checks

| Check | Result |
| --- | --- |
| Complete regression | 170/170 passed, zero failures or errors |
| Later current deployment-profile suite | 21/21 passed |
| Distinct automated cases across those batches | 172, with 19 overlapping cases |
| Exact demo across eleven accounts and both browsers | 36/36 journeys, 150 positive answers and 30 extra Reset guards |
| Visual and semantic account suites | 22/22 each |
| Real HTTPS OIDC app/provider fixtures in Chrome/Edge | 12/12 across five roles and an unentitled account |
| Native keyboard, zoom, review and financial cell inspection | 4/4 controlled Alder cases |
| Isolated Alpine source-focus diagnostic | 18/18 consecutive opens |
| Delayed source-order and stale-access regressions | 2/2 each |
| Hosted Linux Compose with real PostgreSQL/TLS/recovery | 7/7 checks |
| Public dependency advisory metadata | 69 exact pins checked, zero reported advisories, unknowns or yanked releases |
| Type checking | 34 application files passed |
| JavaScript syntax | Both files passed |
| Original artifact identities | Seven frozen files and five supplied inputs unchanged |
| Independent review | Standards 0, Spec 0 remaining findings |

These batches overlap. They must not be added together as a larger pass count.
The 170-case batch collected before two later configuration/encoding cases were added.
The complete 21-case profile rerun covers those additions against the current implementation.
The [machine summary](../evidence/deployment/verification.json) and [traceability](../evidence/deployment/traceability.json) preserve exact scope.

## Repairs and retained observations

Review repaired default HTTPS-port matching, an isolated bootstrap network, misleading recorded-data labels,
and recovery instructions that selected the demo runtime rather than the intended deployment.
The account-password preparation duplication was removed during review.
Further regressions closed unsafe private-home placement and inconsistent Windows password-file encoding.

The first full run retained 168 passes and two failures because its launcher enabled the demo worker.
Those clock-controlled ingestion cases require the documented worker-disabled test configuration.
Both targeted cases then passed, followed by the complete corrected 170-case run.
The first OIDC harness lacked a request annotation, then patched the wrong external HTTP client.
Both intermediate failures remain recorded. The corrected transport kept real state and token validation active.

Two earlier native batches each recorded 3/4.
Their exact intermittent focus-failure cause is not established by the narrow source-order regression.
The latest native batch confirms the named Alder fixture before using its financial oracle and passed all four cases.
An isolated Alpine diagnostic passed 18 consecutive source opens.
These observations do not establish full accessibility conformance or every concurrent desktop condition.

The old exact-recorder field names a historical rehearsal reference, not the executed source attestation.
The recorder now distinguishes that reference from its checkout metadata and supports source archives without Git.
The raw earlier receipt remains unchanged.

## Readiness and remaining responsibilities

The deployment profile is verified within the stated software-engineering scope.
Each operator supplies and verifies actual content rights, source coverage, identity registration,
host/certificate/network controls, backup/key/ledger custody and representative workload evidence.
Manual accessibility, independent human/model evaluation and any applicable pilot approval remain instance-specific.
The earlier 2.095-second search observation and limited 1.706-second warmed repeat remain in the historical ledger.
No representative-performance or broad answer-quality claim follows from the demonstrations.

The original 35 requirements, 47 acceptance scenarios and thresholds are unchanged.
No paid service or external application deployment was performed.
Exports, alerts, watchlists, transcripts, expanded forms and investment advice remain excluded.
Read [the current readiness checklist](readiness.md) before an operator's go-live decision.
