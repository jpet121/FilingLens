# Contributing

FilingLens uses the [MIT license](LICENSE). Preserve its copyright and permission notice when redistributing covered software.
Keep third-party notices and source-content terms intact.

## Make a change

1. Read [the coding standards](CODING_STANDARDS.md).
2. Read the applicable ticket, requirement and acceptance scenario.
3. Preserve unrelated work and all frozen artifact bytes.
4. Make the smallest complete change within the authorized milestone.
5. Test through the agreed HTTP/browser, administrative CLI, parser/evaluation CLI or real-browser boundary.
6. Record failures, repairs and actual verification results.
7. Run separate Standards and Spec reviews before merging.

The installed Matt Pocock workflow remains `to-tickets → implement`, supported by `tdd` and `code-review`.
Do not install a replacement workflow or create duplicate external implementation issues.
The approved local ticket plan is [docs/tickets.json](docs/tickets.json).

## Verify a change

Follow [VERIFICATION.md](VERIFICATION.md) for the local tests and browser commands.
Never use a shared firm's database or publish generated runtime files.
Do not claim live-provider, human-review or production acceptance from fictional fixtures.

For documentation, use short direct instructions and consistent terms.
Follow [the editorial scope](docs/editorial-review.md) and preserve exact UI labels, commands and identifiers.
The public preview does not enable deferred exports, alerts, watchlists or live services.
