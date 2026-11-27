# Recording the local FilingLens demo

Open `https://127.0.0.1:8843/ui/demo-guide` after signing in. Refresh an already-open workspace once to load the current guide and default cutoff. The guide is specific to the signed-in account and includes copyable phrases, exact filter/date settings, and links to actual saved briefs.

The additional corpus is fictional: three issuers, 60 filing/news document versions, 84 parent passage versions and 24 extracted financial cells. Each issuer has four passage versions of every type: 10-K, 10-K/A, 10-Q, 10-Q/A, 8-K, 8-K/A and news. It includes original/amended filings, two corrected/updated news chains per issuer, annual guidance and Q2 financials for 2025 and 2026. Existing sources, passwords and work are preserved. Historical freshness is reported honestly; no live feed is connected.

## A short recording that returns evidence

Sign in as any of `analyst`, `analyst2`–`analyst5`, `supervisor` or `supervisor2`. Select **one** issuer, Alder or Alpine. The separate-scope `outsider` account uses Cedar and retains its cross-scope restrictions. Set **UTC cutoff to `2026-11-20T18:00:00Z`**. Display time zone can remain America/Chicago.

| Exact phrase | Source selections | Expected result |
| --- | --- | --- |
| `What is 2026 full-year revenue guidance?` | 8-K, 10-Q, 10-K, News | Answered; supported guidance with the renewal condition |
| `What is the risk to 2026 full-year revenue guidance?` | 8-K | Answered; bounded conditional inference with its limits |
| `Compare 2026 Q2 revenue year-over-year` | 10-Q | Answered; 30% increase with exact source cells |
| `Compare the filing and news on 2026 full-year revenue guidance` | 8-K, News | Answered; issuer disclosure and attributed publisher report |
| `What changed?` | 8-K, News | Partial; useful cited evidence and an explicit missing-comparison-baseline limitation |
| `Show source timeline` | 8-K, 10-Q, 10-K, News | Partial; attributed dated source entries and stated limits |

Use the first four for an entirely Answered recording. Partial is a supported result with a visible limitation, rather than a search error. Inspect a citation, close it with Escape, and show that the typed question remains intact.

The guide also lists seven source-type examples. Original 10-K uses `2026-03-05T12:00:00Z`; original 10-Q uses `2026-08-01T12:00:00Z` and shows 20%; original 8-K uses `2026-09-02T12:00:00Z`. Amended versions use the default November cutoff. The filing-category selector includes amendments, so choose the base category shown in the guide; do not select unrelated categories for those examples.

## Every account has an appropriate positive path

| Accounts | Demonstration |
| --- | --- |
| Five analysts and two supervisors | Both desk issuers; each owns a real draft, submitted, accepted and returned brief |
| Outsider | Cedar research plus an owned draft/submitted brief; no access to desk issuers or briefs |
| Two supervisors | Research plus other authors' submitted revisions in the review queue; self-review stays excluded |
| Operator | Operations with successful deliveries, a quarantined malformed delivery, a transient/recovered delivery and checkpoints |
| Compliance and Owner | Operations, three clearly fixture-mode evaluation reports, and populated audit events |

Administrative roles keep their existing roles and have no research-source grants. The returned/accepted examples were produced by actual inspection, confirmation, submission and a different authorized reviewer. Preparing a rehearsal does not fabricate state or close acceptance gates. News remains attributed news; unknown questions can still properly abstain.

## Before each recording

From the FilingLens directory, with the local server running:

```powershell
python scripts/demo.py preflight
```

Proceed when it prints **READY**. It checks all 11 configured accounts, 195 exact user/issuer/recipe searches through JSON and browser actions, exact expected outcomes and numeric values, entitled citations, guide pages, saved work, supervisor queues and administrative evidence. The private timestamped receipt binds corpus, application artifact and rehearsal run. Failures are retained and return a nonzero exit code. Recheck after rights, controls or workflow state changes; an earlier receipt is not a permanent guarantee.

If recording consumed drafts or review-queue examples, create fresh owned work, then preflight again:

```powershell
python scripts/demo.py prepare --new-run
python scripts/demo.py preflight
```

Without `--new-run`, preparation reuses the current rehearsal. It is additive and does not clear existing work, change passwords, reset a paused service or override source restrictions. Source fixture identity conflicts fail explicitly. Passwords and receipts stay in the protected runtime, outside the source package. Normal fresh `python scripts/dev.py setup` also prepares this corpus and rehearsal.

Keep intentional denials, empty queries and incident-stop demonstrations separate from the short positive path. A stop requires the existing evidence-bound restoration gate; prepare does not undo it. Local fixture readiness is separate from application acceptance, live data quality, human accessibility, pilot evidence and release authorization.
