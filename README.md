# FilingLens · Source-linked filing research

[Start here](START_HERE.md) · [Demo script](DEMO.txt) · [Verification](VERIFICATION.md) · [Known limits](docs/readiness.md)

## Scenario

An analyst wants to know where an issuer expects sales to land this year.
They type `revnue guidnce?`, inspect the cited filing and save a brief.
A different supervisor checks that exact revision before accepting it.

FilingLens connects each supported answer to its source.
It interprets incomplete questions, corrects supported spelling errors and preserves issuer permissions.
It also calculates supported revenue comparisons from identified source cells.

![FilingLens research workspace with a source-linked answer](docs/images/research.png)

## What you can try

| Task | Example | Result |
| --- | --- | --- |
| Find an issuer | `Aldar Systms` | A suggestion for Alder Systems, subject to your access |
| Complete a question | `where are sal` | A guidance question that you can select before running |
| Correct spelling | `revnue guidnce?` | The corrections and supported guidance, including its renewal condition |
| Ask a natural question | `where are sales expected to land this year?` | An interpretation linked to the 2026 guidance sources |
| Compare revenue | `Compare Q2 2026 revenue year over year` | 30.00%, with both source cells |
| Ask a follow-up | `what about 2025?` | 33.33%, using the prior comparison in the same session |
| Verify a brief | Inspect and confirm each claim | Submission of the verified revision for separate review |

Use the issuer, cutoff and source filters in [the demo script](DEMO.txt) for these examples.
The examples use fictional historical data. They do not use live filings, live news or investment forecasts.

## Start locally on Windows

You need Windows, Python 3.14 and Chrome or Edge.
The first setup needs internet access to download the pinned dependencies and local model.
Download the source from **Code → Download ZIP**, or clone this repository.
Open PowerShell in the extracted project directory.

```powershell
python scripts/verify_frozen.py
python scripts/dev.py setup
python scripts/dev.py run
```

Open **https://127.0.0.1:8843**.
Use `analyst` and its generated password from `.runtime/data/credentials.json`.
The [setup guide](START_HERE.md) explains the local certificate, account roles and shutdown steps.
Passwords, database files and model weights are not included in this repository.

## Research, review and control

Python handles the business rules. PostgreSQL stores durable transactions and supports retrieval.
Local MiniLM embeddings support semantic search. JavaScript handles browser interactions.
Questions and source text stay local during research.
Read [the language decision](docs/language-decision.md) for the Python, Go and Rust comparison.

The charcoal and gold workspace serves eleven separate demo accounts.
Research accounts see only their permitted issuers.
Supervisors review submitted revisions. Operational accounts have separate controls and no research search boxes.

![The source reader keeps the cited document readable](docs/images/source-reader.png)

| Capability | Boundary |
| --- | --- |
| Filing and news research | Recorded development filings and authored synthetic news |
| Source inspection | Exact evidence, version history and current source rights |
| Financial comparisons | Supported consolidated Q2 USD tables with verified units and cells |
| Brief review | Immutable revisions, explicit claim checks and scoped supervisor decisions |
| Operational recovery | Durable stops, rights checks, encrypted backups and separate restoration gates |

## Verification and status

The accepted local build passed **151 regression tests** with real PostgreSQL.
Chrome and Edge passed **36 exact demo journeys**, including **150 positive answers**.
Separate visual, search and guide suites each passed **22 journeys** across all eleven accounts.
Native keyboard, zoom, review and targeted recovery checks also passed.

These are retained local results from November 27, 2026.
[Verification](VERIFICATION.md) links the receipts, repaired findings and reproduction commands.
GitHub checks report their own results. A workflow badge does not replace the local browser evidence.

**Status: public source preview.** Local engineering and demo checks are complete.
Firm application acceptance and production deployment remain held.
Manual accessibility review, an approved corpus, independent evaluation and representative operating evidence are still required.
No paid service, live provider, export, watchlist or alert is enabled.

## Documentation and support

- [Start here](START_HERE.md): setup, sign-in and shutdown.
- [Recording script](DEMO.txt): exact clicks, questions and expected results.
- [Operator runbook](docs/runbook.md): testing, recovery and administration.
- [Completion ledger](docs/completion-ledger.md): requirement and acceptance evidence.
- [Security](SECURITY.md): safe reports and local runtime boundaries.
- [Contributing](CONTRIBUTING.md): changes, tests and review.
- [Language review](docs/editorial-review.md): ASD-STE100-informed scope and measured checklist.
- [Third-party notices](THIRD_PARTY_NOTICES.md): bundled assets and downloaded dependencies.

The project owner has not selected a general source license.
Public access does not grant a project-wide reuse license. Third-party terms remain applicable.

**Search keywords:** FilingLens, SEC filings, EDGAR, 8-K, 10-Q, 10-K, equity research,
semantic search, query expansion, autocomplete, typo correction, local NLP, MiniLM,
source citations, financial analysis, research briefs, PostgreSQL, Python, Windows, accessibility.
