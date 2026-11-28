# Deployment readiness

FilingLens is a configurable self-hosted application. Each operator chooses the infrastructure, data, identity service and acceptance process.
The owner does not need to select those services for all users of this repository.
The [MIT license](../LICENSE) permits adaptation and redistribution under its terms.

## Engineering and operator responsibilities

| Area | Repository capability | Operator verification |
| --- | --- | --- |
| Installation | Pinned dependencies, container package and direct Python entrypoint | Intended host, certificates, network and update procedure |
| Accounts | Clean bootstrap, explicit roles and issuer grants | Account ownership, access review and removal procedure |
| Federation | Optional OIDC code flow with PKCE, nonce and signed ID-token checks | Chosen provider registration, MFA and lifecycle behavior |
| Sources | Strict capture contract, lineage, policy enforcement and source inspection | Actual content rights, capture authenticity, coverage and freshness |
| Retrieval | Local pinned MiniLM, spelling support, expansion and session context | Representative queries and corpus quality |
| Answers | Source-bound guidance and supported exact financial comparisons | Intended question set and independent answer review |
| Recovery | Encrypted backups, durable controls and session invalidation on deployment restore | Separate backup/key/ledger custody and measured restoration |
| Operations | HTTPS, request limits, durable login limits and health checks | Host monitoring, network timeouts and workload limits |
| Accessibility | Recorded automated, keyboard and zoom checks | Manual screen-reader tasks and intended-user review |

Follow [DEPLOYMENT.md](../DEPLOYMENT.md) for setup and operation.
The [verification record](../VERIFICATION.md) identifies actual completed engineering checks.
A live health endpoint is not an application-acceptance receipt.

## Go-live checklist for each instance

- Record the selected host, software versions and configuration.
- Verify HTTPS and database certificates with hostname checks.
- Protect private files, backups, encryption keys and the independent control ledger.
- Verify the configured accounts, issuer scopes and source rights.
- Verify identity join, role change, sign-out and removal with your chosen provider.
- Check the required corpus, timestamps, versions and representative research questions.
- Measure visible latency and recovery under your intended workload.
- Complete manual accessibility and applicable independent evaluation tasks.
- Record open defects, observed failures and unverified obligations.
- Have the responsible operator or owner decide when that instance can go live.

The original 35 requirements, 47 acceptance scenarios and thresholds remain unchanged.
A particular organization's corpus, human exercises, staffed observations and release decision cannot be supplied by a reusable repository.
They remain instance-specific work rather than prerequisites for another operator to configure the software.

## Product limits

The built-in HTTP transport is a development replay, disabled in the deployment profile.
Operators can supply their own permitted captures or adapters through the existing intake contract.
No automatically licensed news feed, paid inference endpoint or unapproved crawler is included.
Captured records remain labeled recorded. They do not become live through configuration alone.

Narrative synthesis is bounded to supported source records.
Financial extraction supports the documented consolidated Q2 USD tables.
Other questions, layouts, periods or currencies can correctly produce gaps or abstention.
No general answer-quality, investment-performance or broad table-extraction claim follows from the examples.

The source uses one schema-wide transaction lock and one serving process.
The retained search-only P95 miss of 2.095 seconds and warmed repeat of 1.706 seconds remain historical observations.
They do not establish representative host performance.
Exports, watchlists, alerts, transcripts and investment advice remain outside the accepted scope.

## Historical evidence

The [earlier local readiness record](readiness-local-2026-11-27.md) preserves the original delivery verdict and unresolved firm gates.
The [source-publication record](github-publication-completion.md) describes the earlier preview publication.
Neither historical record is rewritten as a production approval.
Frozen inputs and original receipts remain unchanged.
