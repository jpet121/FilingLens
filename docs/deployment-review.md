# Configurable deployment — independent review

The installed Matt Pocock code-review skill ran two fresh independent agents for Standards and Spec.
The approved fixed point is `input-baseline`, resolving to `cb73f402f9546d7e7444ba4ee65821e675657035`.
The cumulative commands are `git diff input-baseline...HEAD` and `git log input-baseline..HEAD --oneline`.
The comparison resolves and is nonempty.
Earlier accepted work was reviewed through `3bfd073`.
This continuation was reviewed in increments through `39e52c2`, with follow-up repair checks.

The spec is the owner's reusable-deployment instruction and [the deployment plan](deployment-plan.md).
The standards sources are `CODING_STANDARDS.md`, `CONTRIBUTING.md`, the runbook and applicable scope records.
The Standards axis also applied all twelve installed baseline smell heuristics.
Both agents were read-only. They did not run tests, servers or external mutations.

## Standards

**0 documented-standard violations and 0 remaining smell findings.**

The initial possible password-preparation duplication was removed with a shared preparation function.
The private-home guard rejects source overlap before bootstrap writes keys.
UTF-8 reads consistently cover deployment secrets and administrative password/JSON files.
The image excludes the protocol fixture, which runs in an isolated test schema and private home.
Source-order tests hold actual authorized responses rather than fabricating application results.
The advisory utility discloses incomplete or reported-advisory outcomes and makes no security-certification claim.
Historical failures remain separately retained.

## Spec

**0 remaining findings after repairs.**

The default-port finding is repaired by canonical hostname/effective-port matching.
Bootstrap shares the Compose service network, and actual hosted initialization passed.
Operator captures receive recorded-data labels rather than demonstration-data labels.
The recovery-documentation P1 is closed by deployment-specific backup, restore and account-removal commands.
The Windows demo driver is now clearly scoped to its own runtime.

The private-directory guard and UTF-8 reads support the strict operator profile.
The OIDC browser harness identifies its synthetic identity assurance and preserves local role/issuer authority.
The latest native receipt records four passing controlled runs.
Earlier native failures remain retained without an asserted root cause.
The 170-case batch and later profile checks are described as overlapping evidence covering 172 distinct cases.
They are not presented as a single 172-case run.

Review totals: **Standards 0; Spec 0 remaining findings.**

## Repaired findings and actual execution

| Finding | Repair | Evidence |
| --- | --- | --- |
| Explicit HTTPS port 443 rejected normalized browser hosts | Canonical authority comparison | Default-port red receipt and passing profile cases |
| Bootstrap used a different network from PostgreSQL | Use the Compose project network | Initial six-check and extended seven-check hosted runs |
| Operator captures inherited example-data labels | Separate deployment wording | Operator-label red and review-repairs receipts |
| Recovery commands could select the demo database | Explicit deployment service and instance commands | Extended hosted backup/removal/restore check |
| Password preparation duplicated | Shared account preparation | Standards follow-up and passing profile suite |
| Private bootstrap keys could be written under source assets | Reject overlap with the installed source tree | Private-location red and current profile suite |
| Windows administrative password decoding differed from bootstrap | Explicit UTF-8 file reads | UTF-8 password red and current profile suite |
| A late source response could reopen a dismissed reader | Request generation, pending Escape cancellation and close-event guard | Two red, then two green browser cases |

The first complete regression used an incorrect worker-enabled launcher and retained 168 passes and two failures.
The documented worker-disabled configuration passed both affected cases and the complete 170-case regression.
The later current deployment profile passed 21 cases, including two additions after the full batch collected.
The extended hosted Compose check passed all seven checks, including real recovery commands.

Two earlier native suites recorded 3/4 with an intermittent citation-focus assertion failure.
The source-order regression proves its narrow late-response defect and repair.
It does not prove the exact cause of that earlier native failure.
The final named-fixture native suite passed 4/4, and the isolated Alpine diagnostic passed 18/18.
No full WCAG, representative-load, live-tenant or firm-acceptance conclusion follows from those counts.

The [completion ledger](deployment-completion.md) and [machine results](../evidence/deployment/verification.json)
record final execution separately from static review.
