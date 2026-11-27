# Security and private data

FilingLens is a local experimental source preview.
Use fictional data until the separate firm security and acceptance checks are complete.
Keep the application bound to loopback.

## Report a security issue

Use the repository's private vulnerability reporting option when it is available under **Security**.
If that option is unavailable, contact the owner through their GitHub profile before sharing sensitive details.
Do not post passwords, cookies, private source text, keys, database URLs or backups in a public issue.
No response-time guarantee is offered for this preview.

## Protect the runtime

- Keep `.runtime`, custom runtime directories and browser profiles outside source control.
- Keep credentials and approval keys private.
- Verify the local development certificate before accepting its browser exception.
- Use a dedicated local database for setup and tests.
- Preserve the external control ledger and recovery keys separately from backups.
- Follow the runbook when a stop or recovery fence is active.

Source rights are checked on each read. A role does not grant source rights by itself.
Local encryption and TLS checks do not certify a firm's host, key custody or backup service.
Read [the operational boundaries](docs/runbook.md) and [remaining gates](docs/readiness.md).
