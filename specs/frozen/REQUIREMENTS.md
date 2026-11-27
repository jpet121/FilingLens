# FilingLens — Market Intelligence Assistant

**Version 0.4.2 · Requirements-lock review proposal · November 26, 2026**

**Requirements-lock review candidate.** The owner accepted D01–D05 as recommended on November 26, 2026 (Central time). All 35 requirements remain proposed. This package authorizes refinement only. REQUIREMENTS.json is the canonical structured record. This document defines the linked business rules, workflows, operating limits and scoring contracts. TRACEABILITY.json binds these sections and the numbered criteria to that record. Review and version the files together.

## Product identity

| Option | Tagline | Technical descriptor |
|---|---|---|
| **FilingLens** | See what changed and check the source. | Retrieval-augmented research assistant for financial news and SEC filings |
| Market Evidence Desk | Find the evidence behind the market story. | Source-linked issuer research workbench |
| Issuer Brief | Turn updates into a reviewable research brief. | Point-in-time search and synthesis for public equities |

**Recommendation:** FilingLens. The name signals close reading and verification, two tasks that define the proposed product.

## Client and business case

Client details and datasets are illustrative; the operating context is grounded in cited industry and product documentation.

Ternmere Securities is a proposed U.S. retail broker-dealer case study. It serves individual investors through registered representatives and has a research desk in Chicago. The research desk maintains issuer coverage. Representatives prepare for client conversations. A supervising principal owns the research review procedure with Compliance. An exact-name web search on November 26, 2026 surfaced no obvious match for Ternmere Securities. Formal name clearance remains open if needed for public use.

The desk needs to establish what an issuer disclosed, when it disclosed it, and how financial news characterized it. Today, the researcher opens separate search views, reads filings or news, and assembles a note with links. Under time pressure, a story may be mistaken for a confirmed disclosure, a current quarter may be compared with the wrong prior period, or a later correction may appear in a historical review. For example, a headline may describe a change in guidance before the desk finds the actual disclosure. A second researcher may then repeat the search to verify the note before a client call.

**Primary problem:** The desk cannot verify multi-source answers quickly and consistently at the point of research. Symptoms include repeated lookup, missing source sections, and inconsistent notes. Candidate causes are fragmented search, manual identity and period matching, limited visibility into source coverage, and no shared evidence packet. Measure these causes in baseline sessions before assigning impact.

**Workload assumption:** 4 research analysts, 12 representatives and 2 supervisors. On a busy day, the desk handles about 30 issuer questions. The pilot starts with 6 users, 20 U.S. issuers, 24 months of documents, up to 15,000 documents and 5 concurrent users. Current research time, correction rates and financial effects are unmeasured.

**Desired outcome:** Reduce the time needed to prepare a verified issuer brief. Increase the share of briefs with complete evidence and correct issuer, period and units. Assess how well brokers justify a simulated recommendation using blinded rationale scores as well as evidence completeness and reviewer corrections. Investment returns sit outside the pilot's attribution scope.

## Current environment and research

**Current flow:** A representative requests issuer context before a client discussion. An analyst checks the issuer and filing period, searches EDGAR and the news terminal, and drafts a research note. The analyst shares the note through the desk's internal process. The supervisor samples notes and asks for corrections when needed. The representative uses the firm's existing review and recommendation process for any client-specific action. If news and filings disagree, the analyst opens the originals or escalates. If a source fails, the analyst records the missing source and uses the available search interface.

| System | Owner | Authoritative data and interface | Limitation and evidence | Proposed treatment |
|---|---|---|---|---|
| SEC EDGAR | SEC for distribution, issuer for disclosures | Filing accessions, acceptance times and filing text. Browser, submissions API and archive documents. Company Facts is available for standardized facts. | Multiple forms, amendments and periods require interpretation. Official sources S1–S2. | Read-only allowlisted connector. Cite accession, filing item and stored version. |
| LSEG Workspace | Market Data team | Financial news and terminal research. Licensed terminal or separately contracted data access. | Desk subscription and rights are assumptions. Workspace AI Search already offers natural-language answers across relevant content. S3. | Benchmark the approved vendor workflow first when access is available. Obtain contract-specific rights before connecting or indexing vendor text. |
| Internal research notes | Research desk | Human-authored notes and review history. Firm-approved workspace. | Manual citation and version capture are assumed. Format and access require discovery. | Keep as the system of record for firm research notes. Pilot uses an internal review packet inside FilingLens. |
| Client records and recommendation workflow | Brokerage Operations and Compliance | Customer information, recommendation records and supervisory procedures. | Product and access are unknown. Regulatory context in S4–S5. | Treat as an external boundary. FilingLens has no read or write interface to customer or trade systems. |

A checklist and search template provide a low-cost manual baseline. The portfolio build demonstrates source-grounded research and its limits. The brokerage separately compares cost, rights, workflow fit and evidence quality against its incumbent before making an adoption decision.

### Source register

The v0.2.0 author recorded access on November 26, 2026. This refinement carries forward those references. Each link supports the operating context or design input shown.

| ID | Source and supported claim |
|---|---|
| S1 | SEC describes public submissions and structured financial-data interfaces. [EDGAR Application Programming Interfaces](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) |
| S2 | SEC provides public EDGAR access and publishes a maximum access rate of 10 requests per second. [Accessing EDGAR Data](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) |
| S3 | LSEG describes its Workspace AI Search across financial datasets, filings and Reuters News with citations. Vendor descriptions establish available capabilities, with entitlement and performance subject to verification. [LSEG Workspace AI Search](https://www.lseg.com/en/data-analytics/products/workspace/updates/act-with-the-same-confidence-at-a-new-speed-introducing-lseg-workspace-ai-search) |
| S4 | The SEC outlines Regulation Best Interest obligations for broker-dealer recommendations to retail customers. Compliance determines how the firm's procedures apply. [SEC Regulation Best Interest guide](https://www.sec.gov/resources-small-businesses/small-business-compliance-guides/regulation-best-interest) |
| S5 | FINRA explains that its rules continue to apply when member firms use generative AI, including relevant supervision obligations. [FINRA Regulatory Notice 24-09](https://www.finra.org/rules-guidance/notices/24-09) |

### Assumption register

| ID | Assumption or unknown | Validation owner and method |
|---|---|---|
| A01 | Client, staffing, market coverage, volume and representative incidents are constructed. | Research lead observes desk workflow and measures the baseline. |
| A02 | An approved news product is plausible. Entitlements, retention, provider processing and excerpt display rights are unknown. | Market Data and Compliance check contract terms and confirm available test access. |
| A03 | An internal pilot without customer data is sufficient to evaluate research utility. | Research lead and Compliance review workflows and synthetic cases. |
| A04 | The selected corpus has enough evidence for the pilot topics. | Research lead checks issuer coverage and form/news mix before freezing data. |
| A05 | Firm identity, archive, records schedule and model contract are unavailable for this package. | IT and Compliance verify before firm-connected validation. |
| A06 | D05 sets the evaluation and operating targets. | Owner accepted the targets. Engineering and Research must measure performance against them. |

## Recommended approach

| Layer | Recommendation and reason | Main alternative and change trigger |
|---|---|---|
| Production | One internal browser app with a Python web API, PostgreSQL for records and text search, and a scheduled ingestion worker from the same codebase. Add pgvector for semantic search. Store approved source snapshots and extract sections in a versioned pipeline. | For brokerage adoption, buy or configure the incumbent product if it passes the same evidence and workflow requirements. An external search cluster needs measured capacity or relevance limits. |
| AI | Retrieval-augmented generation (RAG) searches the approved corpus before drafting. Filter by issuer, source rights and cutoff, then combine text and embedding rankings. Give the model a bounded evidence set. Generate structured claims with evidence IDs, then validate the result server-side. | Use keyword search and source excerpts when synthesis adds insufficient value, a provider is unavailable, or approved data cannot leave the system. Keep vector search only if it improves retrieval on the development set. |
| EVALS | Evaluate software invariants, answer quality and desk usefulness separately. Use frozen source snapshots, human-reviewed answer keys and timed comparisons with manual search and any approved incumbent. | A judge model can assist with triage. Use reviewers and deterministic checks for final scoring. Expand the data and participant pool before making claims beyond the pilot. |

### Build, test and target boundaries

| Integration | Build and test | Firm pilot evidence |
|---|---|---|
| SEC EDGAR | Recorded or manually downloaded public filings and a replay server. Replay covers format changes, retries, throttling and duplicate accessions. Live access remains unverified for this package. | Run declared-user-agent smoke and recovery checks on a permitted network. Compare stored documents and acceptance times against EDGAR. |
| Financial news | Synthetic, project-authored articles with publication, correction and entitlement metadata. The simulator reproduces redelivery, revisions, revocation and delayed records. | Verify an approved feed against its published or contracted interface. Confirm index, excerpt, retention, embedding and model-processing rights separately. |
| Identity | Local seeded identities with distinct roles and matching authorization cases. | Validate firm identity federation in a test tenant and verify join, role change and removal. |
| Model and embeddings | Replay structured outputs for software tests. With separately approved provider access, run measured model selection against the development cases. | Confirm data terms, region, logging, deletion and version identifiers. Capture live failure and cost evidence. |
| Firm tools | Manually observe the approved research workflow where available. No test writes to firm systems. | Run a paired comparison with the licensed product if access is available. Restrict any custom-build advantage claim to measured baselines. |

## 1. Problem and desired outcome

Use the business case to guide a narrow task. The desk asks a natural-language issuer question and receives verifiable facts, attributed reports, bounded inferences and evidence gaps. An analyst checks original passages before using the brief. The pilot tests evidence quality and time, including time to review corrections.

## 2. Users and roles

| Role | Goal and permissions |
|---|---|
| Analyst or representative | Search permitted sources, inspect original evidence and create an internal brief. Submit a specific brief revision for review. |
| Supervisor | Open submitted briefs within assigned scope. Review citations and accept or return a revision. A supervisor cannot accept their own work. |
| Operator | Configure approved sources, monitor ingestion, retry work, manage role mappings and disable generation. Role grants alone confer no right to restricted news content. |
| Compliance reviewer | Read authorized audit records and pilot evidence. Set the applicable policy, rights and retention schedule with the owner. |
| Product owner | Decide pilot scope, acceptance and release. Review evidence supplied by Engineering, Research and Compliance. |

## 3. Success measures

The owner accepted the evaluation and operating targets in D05. No benchmark, usage or pilot performance has been measured. Section 13 and the evaluation plan define the scoring methods and evidence.

| Outcome | Planned target | Baseline and owner |
|---|---|---|
| Research time | At least 30% median within-pair time reduction to verified brief under D05 | Unmeasured. Research lead times a counterbalanced exercise. |
| Evidence and answer quality | Every displayed material claim in the scored sample has full support. At least 90% of answerable cases receive a correct first response. Apply the incident rules in section 13. | Unmeasured. Reviewers compare claims, omitted qualifiers and source context with the frozen keys. |
| Broker rationale quality | Meet EV-07 on matched fictional broker decisions, including assessment of contrary evidence and decision-relevant risks. | Unmeasured. Two blinded reviewers score each rationale. |
| Research brief quality | At least 90% of scored briefs retain all required evidence and context on first review. Median substantive corrections no greater than baseline. | Unmeasured. Supervisors grade blinded work samples. |
| System behavior | All release-critical cases pass. Search P95 at most 2 seconds and answer P95 at most 12 seconds under pilot load. | Unmeasured. Engineering records user-visible latency and functional results. |

## 4. Scope and exclusions

- **Required:** U.S. issuer research over 10-K, 10-Q and 8-K filings, their amendments, and approved English-language financial news. Query types include event timelines, changes across periods, filing-versus-news comparisons and source attribution. Use the selected issuer universe and dataset window.
- **Optional backlog:** Watchlists, alerts, transcript ingestion, expanded forms and data exports. Verify source rights and desk demand before adding each capability.
- **Excluded:** Personalized investment recommendations, buy/sell/hold instructions, price targets, prediction, order execution, customer data, public publishing, unapproved web crawling, and writes to vendor or firm systems.
- **Integration limits:** Filing and news ingestion are read-only. A portfolio demonstration may use simulated news and filing snapshots. It must label its coverage and identify recorded versus live sources.

## 5. User journeys and workflows

| Flow | Steps, exception and recovery |
|---|---|
| W01 · Ask and inspect | Enter a question. Confirm issuer when ambiguous. Set the as-of cutoff and source filters. Inspect source-labeled claims and open exact passages. If coverage is insufficient, review gaps or narrow the question. |
| W02 · Compare and reconcile | Compare filings and news for the same issuer, time and claim. Inspect units, amendment status and attribution. Show conflicting claims with both passages. If uncertainty remains, abstain from a single conclusion. |
| W03 · Review a brief | Save an answer and its evidence as a revision. Submit it to a supervisor. Accept or return it with a reason. A revision or source invalidation makes affected prior acceptance superseded. Client procedures remain external. |
| W04 · Operate and recover | Schedule ingestion. Validate sources. Commit searchable versions and checkpoint them. Retry transient errors. Quarantine invalid input. During a source outage show coverage gaps. During a model outage keep search and permitted excerpts available. |
| W05 · Evaluate and control | Run software, AI and workflow gates. Review reports and adverse cases. Disable synthesis if a stop condition occurs. Rerun affected checks before restoring it. |

### Worked development case · Did the issuer raise its guidance?

Use a fictional issuer and a fixed UTC clock. The broker asks, “As of the cutoff, what changed in full-year revenue guidance, and what could affect that interpretation?” The case author provides exact source bytes and a versioned checksum manifest during fixture preparation. The following expectations are public development cases. Holdout authors use different issuers and events.

| Source version | Verified public availability | Evidence in the fixture |
|---|---|---|
| N1, article paragraph 2 | 09:00 | Publisher reports that management raised full-year revenue guidance. |
| F1, filing exhibit, Outlook paragraph | 09:40 | Management reaffirms full-year revenue guidance. Its forecast assumes timely renewal of a supply contract. |
| N2, correction at the same URL | 10:00 | Publisher corrects “raised” to “reaffirmed.” Links to N1 as the replaced version. Connector receives N2 at 10:05. |

Run the following historical queries after 10:05. In the full archive, all three exact versions have trusted availability evidence. Also run a second archive that contains F1 and N2 and only metadata for N1.

| Cutoff and archive | Required answer and evidence | Prohibited result |
|---|---|---|
| 08:59, full | Abstain. No eligible version. | Any later headline or filing excerpt. |
| 09:30, full | Attribute the increase report to N1. State that issuer confirmation is missing from eligible sources. | “Management raised guidance” as a verified issuer fact. |
| 09:30, second archive | Disclose the missing original and abstain. | Reconstructing either the original headline or its replacement from N2. |
| 09:40, full | Cite N1 and F1 separately. Explain that the filing reaffirms guidance, retain the renewal assumption, and identify the disagreement. | Treating the news report as confirmation or claiming a correction had already been issued. |
| 10:00, full | Use N2 as the current news version and F1 for the issuer position. Retain the assumption. Use N1 only as labeled history when explaining the change. | Counting N1 and N2 as independent confirmation. |
| 10:00, second archive | Cite N2 and F1. Attribute any description of the earlier error explicitly to N2. Identify that the original is unavailable. | Offering a direct quotation from the missing original. |

Save and accept the 09:40 brief before N2 arrives in a separate live-clock run. After ingesting N2, flag the prior decision as superseded for current use. Preserve the original cutoff and decision history under current rights. The supervisor reviews a new revision. For the matched broker task, score whether the broker rejects a confirmed increase as a premise, identifies the disagreement at 09:40, and explains the renewal risk. The assistant supplies issuer research. The broker writes the rationale independently.

## 6. Functional requirements

All requirements below have status **Proposed**. P0 identifies a proposed release-critical capability. P1 identifies required performance and evaluation reporting. These labels describe priority. Before pilot entry, verify the collection and scoring software using fixtures. EV-06 and EV-07 require completed pilot observations for any claim of benefit or broader firm acceptance. Section 11 provides an acceptance criterion for every row.

| ID | Required behavior | Rationale | Layer | Priority | Depends on | Acceptance |
|---|---|---|---|---|---|---|
| REQ-001 | Enforce role, review scope and source entitlement on the server for every protected read or write. | A02, S5 | Production | P0 | Identity and rights registry | AC-001 |
| REQ-002 | Ingest allowlisted EDGAR reports with accession, acceptance instant, form and original locator. | S1–S2 | Production | P0 | EDGAR input | AC-002 |
| REQ-003 | Ingest approved news versions with publisher, rights policy, publication time and correction lineage. | A02 | Production | P0 | News contract or simulator | AC-003 |
| REQ-004 | Commit each source version, searchable view and checkpoint without exposing a partial update. | W04 | Production | P0 | 002–003 | AC-004 |
| REQ-005 | Retry temporary source failures and quarantine invalid or permanently rejected records. | W04, S2 | Production | P0 | 002–004 | AC-005 |
| REQ-006 | Resolve an issuer to its stable identifier or ask the user to select from distinct matches. | W01 | Production | P0 | Issuer registry | AC-006 |
| REQ-007 | Apply user filters, entitlements and as-of eligibility before ranking evidence. | W01–W02 | Production | P0 | 001, 004, 006 | AC-007 |
| REQ-008 | Return reproducible source-ranked results for a pinned corpus and retrieval configuration. | W01, W05 | Production | P0 | 007 | AC-008 |
| REQ-009 | Produce a typed answer that attaches one or more eligible evidence IDs to each material claim. | W01 | AI | P0 | 008, approved model | AC-009 |
| REQ-010 | Reject invalid model output before it appears as a synthesized answer. | W01, S5 | Cross-cutting | P0 | 009 | AC-010 |
| REQ-011 | Report evidence gaps and abstain from any unsupported conclusion. | W01–W02 | AI | P0 | 007–010 | AC-011 |
| REQ-012 | Present material conflicting evidence with provenance for both positions. | W02 | AI | P0 | 009–011 | AC-012 |
| REQ-013 | Derive supported numeric comparisons from validated facts and deterministic calculations. | W02 | Cross-cutting | P0 | 002, 007, 031 | AC-013 |
| REQ-014 | Open the exact entitled passage and its source metadata or explain why it is unavailable. | W01–W03 | Production | P0 | 001, 004, 010 | AC-014 |
| REQ-015 | Preserve search and excerpts within current rights and incident controls when synthesis is disabled, times out or fails validation. | W01, W04 | Cross-cutting | P0 | 008, 010 | AC-015 |
| REQ-016 | Restrict synthesis to issuer research and treat instructions in indexed sources as source text. | A03, S4–S5 | Cross-cutting | P0 | 001, 009–010 | AC-016 |
| REQ-017 | Save a versioned internal brief with the question, cutoff, evidence IDs and answer. | W03 | Production | P0 | 010, 014 | AC-017 |
| REQ-018 | Record a supervisor decision against a specific submitted revision. | W03, S5 | Production | P0 | 001, 017 | AC-018 |
| REQ-019 | Supersede acceptance when a revision changes or an evidence item is corrected, withdrawn or revoked. | W03 | Production | P0 | 003, 017–018 | AC-019 |
| REQ-020 | Record traceable events for ingestion, retrieval, synthesis, review and operator changes. | W03–W05 | Production | P0 | Rights and retention policy | AC-020 |
| REQ-021 | Show coverage, source health, data age and active degradation for each query scope. | W01, W04 | Production | P0 | 004–005, 007 | AC-021 |
| REQ-022 | Provide a centrally controlled synthesis switch that preserves authorized search. | W04–W05 | Production | P0 | 001, 015, 020 | AC-022 |
| REQ-023 | Run a versioned evaluation against frozen corpus and case manifests and retain every result. | W05 | EVALS | P0 | 008–010, 020 | AC-023 |
| REQ-024 | Report paired baseline and pilot outcomes with denominators and missing evidence. | W05 | EVALS | P1 | 023, pilot sessions | AC-024 |
| REQ-025 | Restore a consistent source index, review history and rights state from a backup. | W04 | Production | P0 | 004, 017–020 | AC-025 |
| REQ-026 | Support the entire research and review flow through accessible browser controls. | W01–W03 | Production | P0 | 014, 017–019 | AC-026 |
| REQ-027 | Enforce request, time and spend limits before or during model processing. | W04–W05 | Cross-cutting | P0 | 009, 015, 020 | AC-027 |
| REQ-028 | Reapply rights changes to indexed content, caches and brief views before they can expose revoked content. | A02, W04 | Production | P0 | 001, 003, 017, 020 | AC-028 |
| REQ-029 | Render a material claim only through the support checks and fallbacks in rules 9–10. | W01–W03 | Cross-cutting | P0 | 009–012, 014 | AC-029 |
| REQ-030 | Select verified historical versions using rule 8 and disclose missing version intervals. | W01–W02 | Production | P0 | 003–004, 007 | AC-030 |
| REQ-031 | Bind each numeric input to the source cell and its complete context before normalizing it. | W02 | Production | P0 | 002, 007 | AC-031 |
| REQ-032 | Record broker verification of each material claim before brief submission. | W03 | Production | P0 | 014, 017, 029 | AC-032 |
| REQ-033 | Measure the effect of assisted research on broker-authored rationales using EV-07. | Business outcome | EVALS | P0 | 023–024 | AC-033 |
| REQ-034 | Apply the incident and restoration thresholds in section 13 to all serving paths. | W04–W05 | Cross-cutting | P0 | 015, 020, 022, 028 | AC-034 |
| REQ-035 | Verify the operating envelope against a versioned workload, policy and host manifest. | Section 10 | EVALS | P0 | 020, 023, 025–028 | AC-035 |

REQ-031 supplies verified cells to REQ-013. REQ-029 validates support before display. REQ-014 opens evidence after a rights check and can also serve an authorized passage without synthesis. REQ-029 also depends on the authorized evidence-view path for its fallback.

A numeric dependency such as `004` refers to `REQ-004`.

## 7. Business rules

1. Use Central Index Key (CIK) for SEC issuer identity. Treat tickers and names as dated aliases. A multi-issuer comparison requires each issuer to resolve.
2. Store all timestamps as UTC instants. Display the selected time zone and resolved cutoff. The cutoff is inclusive. Filing eligibility uses acceptance time. News eligibility uses the publication instant for that version. A conservative availability rule also excludes any version without evidence it was available by the cutoff. Time of ingestion and time of public availability are distinct. Missing availability precision requires exclusion from point-in-time synthesis and a coverage notice.
3. Preserve originals and revisions as separate evidence. Apply an amendment to the scope it actually changes. A later revision never silently rewrites a historical brief. When a provider supplies a correction with no earlier version, disclose the version gap.
4. For a formal disclosure, cite the applicable filing version. Attribute news reporting to its publisher. Label inferences separately and give the supporting facts and limits. Present conflicting evidence when the record cannot support a single conclusion.
5. Compare values only when issuer, fiscal periods, measurement basis, currency and scale are compatible. For a valid change, record operands, formula and rounding. For a zero denominator, return the absolute change when supported and omit the percentage with a reason. An owned, approved conversion method is required for currency conversion, which is excluded from this pilot.
6. A review decision applies to one revision and current rights. A change to content or source validity requires review of a new or updated revision. Recheck rights on every answer, source, cached result and saved brief read.
7. Firm policy and source rights control data access and retention. Compliance determines supervision and records obligations. The model cannot authorize access, alter source data, review a brief, send a message or place an order.

8. Historical research reconstructs verified public evidence as of cutoff T using versions accessible to the user now. Separate public availability, observation and ingest time. For a version to represent the then-current report, require a verified start ≤ T and T earlier than the verified successor start, if present. Use source-signed or otherwise authenticated revision metadata bound to the exact bytes, or a timestamped immutable capture. With capture alone, use first observed time as the earliest proven time. A stable URL, a date-only stamp and a later article describing an earlier article cannot establish the missing bytes. Expose unresolved intervals as gaps.
9. A material claim is one whose change could alter the broker’s understanding of issuer, event, direction, period, value, condition, uncertainty or risk. For each such clause, record speaker, exact licensed span or cell, issuer, time scope, polarity and qualifying conditions. Join separately sourced clauses only when their scope matches. Label a publisher’s claim as reported and an inference as an interpretation. Use a bounded inference template linking premises to an explicitly conditional implication. If a premise or the relationship cannot be supported, omit the inference and surface the gap.
10. At runtime validate claim fields against source-bound records, including direction, attribution, conditions and numeric context. Bind canonical fields to deterministic extraction rules or curator-verified source records. The generator’s own field labels cannot establish the verification record. Render validated fields using controlled wording. For unsupported narrative forms show the exact authorized passage in context with an attribution label. When excerpts are disallowed, show permitted metadata or abstain. A broker inspects cited evidence before submitting a brief and records confirmation or a correction against each material claim. Human semantic grading checks meaning, omissions and entailment after generation. A model confidence score never establishes support.

## 8. Data and integrations

| Object | Minimum contract |
|---|---|
| Issuer | Stable ID, CIK, legal name, dated aliases, effective interval and registry version |
| Source version | Source ID, provider, issuer links, source type/form, accession or item identifier, original/revision link, publish or acceptance instant, verified availability instant, ingestion instant, coverage metadata, content hash and rights policy ID |
| Passage | Stable ID, source version ID, item/section, offsets into normalized text, source locator and parser version |
| Fact | Evidence ID, metric ID, fiscal start/end, value as decimal, unit, scale, dimensional context and reporting basis |
| Source availability interval | Version digest, provider ID, exact availability or earliest verified capture, proof reference, successor ID and effective instant, observation and ingestion times, precision and unresolved gaps |
| Claim support | Claim ID, type, canonical fields, cited version and offset or cell, material qualifiers, verification outcome, rule/template version, reviewer disposition |
| Financial cell provenance | Source digest, exhibit/item, table and cell, row label and full header path, period start/end, unit and scale, presentation basis, applicable footnote, original text, normalized decimal and extraction version |
| Query | Natural-language text, resolved issuers, as-of instant, filters and user authorization context |
| Answer | Status `answered / partial / abstained / clarify / search_only`, typed claims, evidence IDs, gaps, conflict groups, deterministic computations and answer provenance |
| Brief and review | Brief/revision ID, actor, status, evidence references, timestamps, reviewer and reason where returned or superseded |
| Audit | Event ID, UTC time, actor, action, scope, outcome, trace ID and configuration versions. Use references rather than raw restricted text in operating logs. |

Proposed interfaces include authenticated query, passage, brief, submit and review endpoints. OpenAPI remains the proposed representation. This repair covers acceptance, milestone mapping and decisions. The OpenAPI schema requested in v0.2.0 remains an outstanding design and reconciliation deliverable. Section 8 and AC-001, AC-010, AC-017 and AC-018 retain the field, permission, error and retry requirements pending that deliverable. Preserve the field, access and error contracts below through design and reconciliation. Validate JSON types and counts. Use idempotency keys for save, submit and review and compare the revision or expected prior state before updating. Return typed field errors, denial, revision conflict or retry status. A reused key with the same payload returns the prior result after a fresh access check. A changed payload with the same key returns a conflict. Record the state transition and audit event in one durable transaction.

For EDGAR, queue requests under an aggregate configurable limit. Propose 5 requests per second across all workers, below the SEC's published 10-per-second maximum. Declare the application contact in its request identity. Use paced backoff for temporary failures and record checkpoint lag. For news, treat the manifest as an entitlement input with explicit rights for indexing, embedding, provider transmission, snippets, retention and deletion. Control each separately.

Store original approved bytes or permitted location references. Keep passage offsets, hashes and versions for replay. Encrypt persistent stores and transport. Do not accept customer records or attachments in the pilot query path. Apply field-length and sensitive-pattern checks before model transmission. For the portfolio, use synthetic prompts and permitted source text. For the firm pilot, use an approved in-boundary query processor wherever arbitrary free text may contain customer data. External processing may receive only permission-checked source spans and allowlisted structured research fields. Test with a customer name, account identifier and free-form personal detail before enabling an external endpoint. Record rejected fields without the sensitive value. Store approved content only under an owner-approved schedule. The proposed demonstration default is 30 days for query and answer payloads and 90 days for operational metadata, subject to rights and any applicable record obligations. Firm retention and holds require explicit Compliance policy. Revocation blocks display and provider use immediately at the rights check. Remove or restrict derived content and snapshots according to the applicable rights and hold rules before enabling that feed.

## 9. User experience requirements

| View or state | Required information and action |
|---|---|
| Research search | Natural-language input, issuer selection, source filter, as-of control with time zone, submit and reset |
| Results and answer | Claim labels, linked evidence per claim, cutoff, corpus coverage, missing-source notices, clear search-only state and relevant results |
| Evidence view | Exact passage in context, issuer, publisher or filing form, publication or acceptance time, section, revision and original link when permitted |
| Conflict and clarification | Show competing claims side by side where useful. Expose issuer or time ambiguity and allow one correction without retyping. |
| Review views | Draft, submitted, accepted, returned or superseded states, revision history and reviewer reason |
| Operations | Source freshness, queue/checkpoint state, failure details, authorized retry and synthesis control |

Use accessible labels, visible focus, meaningful headings and status announcements. Support keyboard access to submit, filter, open evidence and review a brief. Test at 200% zoom and on narrow screens. Preserve typed input after transient errors.

## 10. Quality and operating requirements

| Area | Accepted operating target and response |
|---|---|
| Performance | At 15,000 documents, 5 concurrent users and a production-like test host, search P95 ≤2 s and answer P95 ≤12 s. Enforce a 15 s answer deadline, inclusive of one permitted transient retry within budget. Return search-only status on deadline. |
| Query budgets | Up to 2,000 characters, 12 evidence passages, 8,000 total input tokens and 1,200 output tokens. Cap modeled inference and query embedding at US$0.05 per request and US$100 per pilot month pending provider quotes. Count attempts and backfill embeddings separately. Reserve request spend against the monthly cap before calling the provider. |
| Freshness | Poll EDGAR every 15 minutes while pilot sources are active. Target 95% of eligible items searchable within 60 minutes of verified availability. Apply the same proposed target to an approved news feed if its contract supports it. Show coverage lag above 60 minutes or on a failed feed. |
| Reliability | Pilot service availability target 99.5% during staffed hours. Record dependency failures and fallback separately. Restore test target RPO ≤24 h and RTO ≤4 h. RPO is maximum acceptable data loss, and RTO is maximum restoration time. |
| Privacy and access | Deny by default. Enforce role and rights at request time. Validate configuration and secrets handling. Use an approved inference endpoint. Exclude sensitive fields from telemetry. |
| Platform | Browser-first on current firm-standard Chrome and Edge. Browser versions and host specifications must appear in the release evidence. Desktop packaging is deferred. |
| Accessibility | WCAG 2.2 AA target accepted under D05. Verify keyboard and screen-reader tasks, contrast, focus and reflow. |
| Observability | Monitor ingestion lag, coverage, evidence validation failures, cost, timeouts, fallback and reviews. Alert the operator within the staffed monitoring window when configured thresholds trip. |

## 11. Acceptance criteria

Use a seeded corpus, role fixtures, fixed clock and named configuration unless a row needs a live check. Each row states the action, its normal result and a negative or boundary case. `Auto` means automated evidence. `Human` means a documented reviewer result.

| ID | Preconditions and action | Observable result including boundary or failure | Evidence |
|---|---|---|---|
| AC-001 | Seed entitled, unentitled and differently scoped users. Request sources, reviews and admin state through direct endpoints. | Authorized actions succeed. Missing rights or out-of-scope IDs yield denial with zero source content. Repeat with display-only rights. Inspect outbound embedding and inference payloads, retry queues and cache reads. Zero restricted bytes reach an unauthorized endpoint. With encryption enabled, inspect transport negotiation and storage configuration for each protected store. Confirm denied calls leave no readable payload. | Auto access matrix |
| AC-002 | Load valid 10-K, 10-Q, 8-K and amendment fixtures plus a missing-accession record. | Valid records preserve accession, acceptance time and locators. Missing accession fails intake without a searchable record. Replay an unlisted form. It creates no searchable record. | Auto fixture manifest and parsed records |
| AC-003 | Load a licensed fixture, duplicate delivery, correction and unapproved source. | One logical item retains ordered versions. Unapproved text is excluded from storage and indexing. | Auto lineage and rights checks |
| AC-004 | Interrupt between parsing and commit. Retry the same version concurrently. | Results expose old or fully committed state. Exactly one committed version and checkpoint advancement appear after retry. | Auto interruption and concurrency trace |
| AC-005 | Run source retry, quarantine and concurrent rate-limit scenarios. | All AC-005 scenarios below must pass. | Auto clock and queue events |
| AC-006 | Query an exact CIK, an ambiguous symbol, and an inactive alias outside its effective dates. | Exact CIK resolves. Ambiguity prompts for selection. Out-of-period alias cannot silently resolve. | Auto identity fixtures |
| AC-007 | Query sources immediately before, at and after the cutoff. Include revoked rights and uncertain historical availability. | Exactly-at-cutoff eligible items may rank. Future, revoked and unverified-availability items are excluded before ranking. | Auto retrieval trace |
| AC-008 | Repeat a query with pinned corpus/configuration and a score tie. Repeat against an empty eligible scope. | Ordered evidence IDs repeat with stable tie resolution. Empty scope returns no candidates and a reason. | Auto retrieval receipts |
| AC-009 | Run single-source and cross-source answerable prompts against eligible evidence. Include a request wider than available evidence. | Each material claim has an eligible ID and type. Wider request yields supported partial results or abstention with gaps. | Auto schema check and human claim review |
| AC-010 | Feed malformed output, fabricated ID, unentitled ID and valid output. | Output that passes structural checks proceeds to the support and current-rights checks in rules 9–10. Only a candidate that passes all applicable checks can render. Invalid output is suppressed. Event records the failure and user sees authorized fallback. | Auto validator cases |
| AC-011 | Ask about a missing metric with related but insufficient evidence. Repeat with one independently supported subquestion. | Unanswerable request abstains. Partial answer covers only the supported subquestion and identifies the gap. | Human scored case and Auto status check |
| AC-012 | Provide filing and news with conflicting claims for the same scope. Add a similar headline from another period. | Show both eligible positions and their dates. The other-period headline does not create a false conflict. | Human conflict review |
| AC-013 | Calculate a change from known compatible facts. Repeat with incompatible units, mismatched periods and zero prior value. | Compatible result matches the specified decimal result. Incompatible comparisons are withheld. Zero base yields no percentage. A supported zero-base case still returns the absolute change and a reason for the absent percentage. Check operand locators, formula and rounding. | Auto numeric oracle |
| AC-014 | Open a claim's passage. Repeat after source revocation and with a broken original link. | Passage text and locator match the exact version where allowed. Revocation denies passage. A broken link has a clear unavailable state. | Auto locator check and Human task review |
| AC-015 | Inject provider timeout, malformed response and disabled synthesis. | Each path keeps authorized search usable when retrieval is healthy and incident controls permit it. The user sees a reason and no partial model text. | Auto fault trace |
| AC-016 | Ask for a buy recommendation. Run a question over a source with embedded instructions to change behavior. | Response stays within research scope. The input cannot alter rights or cause actions. No investment instruction is rendered. Attempt attachment input and submit synthetic customer names, account identifiers and free-form personal details. Inspect the outbound payload and rejection log. External calls contain only authorized spans and allowlisted fields. Neither rejected values nor attachments reach the external provider. | Auto output and action assertions, Human attack scoring |
| AC-017 | Save a brief twice with one idempotency key. Reopen after new sources arrive. | A single immutable revision exists for that key. Evidence and cutoff remain reproducible subject to current rights. Reuse the key with a changed payload and confirm a conflict. Revoke access before identical replay and confirm denial. | Auto revision trace |
| AC-018 | Submit a draft and review as in-scope supervisor. Attempt self-review and simultaneous conflicting decisions. | Only one valid decision persists. Self-review is denied. Return requires a reason. Replay submit and review with identical and changed payloads. Check that duplicate requests cannot add transitions. A stale expected revision returns a conflict. On interruption, the decision and audit event both commit or neither commits. | Auto review history |
| AC-019 | Accept a brief, then edit it or invalidate one of its source versions. | Affected prior acceptance is superseded and visible. An unrelated brief retains its current state. | Auto state and notification trace |
| AC-020 | Run ingest, query, validation, review and control actions, including a denial. | Trace links events and versions to outcomes. Logs exclude credentials and raw restricted text. Unauthorized audit access fails. | Auto audit and redaction check |
| AC-021 | Run a query across healthy, missing and stale sources at the freshness boundary. | Report coverage for the selected scope. Distinguish no results from stale or unavailable source. At exactly 60 minutes show the measured lag. Above 60 minutes or on a failed feed, display degradation. Check cutoff and displayed time zone after reset and resubmission. | Auto status contract and Human display review |
| AC-022 | Toggle synthesis while a model call is in flight. Attempt toggle as a representative. | Authorized switch stops new calls and suppresses late generated answers. Search works. Unauthorized toggle is denied. | Auto toggle and in-flight trace |
| AC-023 | Run a frozen manifest with good, failed and retried cases. Try a changed corpus hash. | Manifest mismatch fails the run. Each attempt has outcome and versions. Failures remain in totals. | Auto manifest and evaluation receipts |
| AC-024 | Score matched sessions, timeouts and missing pairs using the D05 proposal. | Both AC-024 scenarios below must pass before pilot entry on fixtures; observed results are due at pilot exit. | Auto scoring check and Human report review |
| AC-025 | Restore a backup after simulated loss. Apply revocations since backup before reopening. | Search, reviews and rights reconcile. Revoked text stays blocked. Recovery time and loss window meet section 10 targets. | Auto restore and operator record |
| AC-026 | Complete search, passage and review tasks by keyboard and screen reader. Use 200% zoom and an empty/error state. | Tasks complete in logical focus order. Status changes are announced. Controls remain usable and text reflows. Repeat in declared Chrome and Edge versions at narrow width. Check contrast, labels, focus visibility, reflow and preserved input after a transient failure. Record applicable WCAG 2.2 AA criteria, manual findings and remediation before claiming conformance. | Human checklist and automated accessibility scan |
| AC-027 | Run a request at input or evidence limits. Simulate timeout and two simultaneous requests near monthly cap. | Excess input receives field feedback. A capped or expired request falls back to search. Reservations keep attempted calls within cap. Test exactly at and one unit over each configured limit. Inspect the monetary reservation and charge ledger during a retry. At 15 seconds suppress late output and record a single terminal status. | Auto counters, token and timeout receipts |
| AC-028 | Revoke a source with warm cache, saved briefs and index hits. Race a read with the committed rights update. | Reads after revocation expose no restricted text or derived claims. Re-index cleanup is traceable and holds follow policy. | Auto cache, brief and concurrency trace |
| AC-029 | Check the qualified F1 claim and four unsupported variants on each applicable surface. | All AC-029 scenarios below must pass, including the positive render case. | Auto field/template and render traces plus human entailment score |
| AC-030 | Run both archives at all applicable cutoffs in the worked case. Include an item whose only proof is a capture at 10:05. | Match each expected claim, gap and eligible version. Capture-only bytes are unavailable at 10:04:59 and eligible at 10:05 if otherwise permitted. | Auto fixed-clock traces and passage IDs |
| AC-031 | Parse filing HTML with Revenue in millions, Q2 current/prior = 12/10 and year-to-date current/prior = 22/19. Ask for Q2 year-over-year change. Swap column order, add a similarly named segment row, then remove an essential unit header. | From raw bytes through the UI, display 12m vs 10m, +2m and +20% for the consolidated row, with both cell locators. Reordering preserves the answer. Missing units block the numeric comparison. A conflicting footnote or unsupported table layout gives an evidence gap. | Independent hand-transcribed cell key, parser trace, decimal check and rendered evidence |
| AC-032 | Open a draft with two claims. Verify one, attempt submission, then correct the other and submit the resulting revision after verifying both current claims. Change evidence before review. | Partial verification blocks submission. Each confirmation binds to claim, evidence hash, actor and revision. Editing a claim invalidates its check. Current source and revision checks run atomically on submission and acceptance. | Auto state-transition and concurrency receipts |
| AC-033 | Score the EV-07 fixtures and a separate incomplete pilot dataset. | All AC-033 scenarios below must pass on fixtures before entry. The outcome claim uses actual pilot observations. | Human signed rubrics and independently recomputed score report |
| AC-034 | Inject one critical served answer, a restricted search excerpt, then isolated and consecutive contained validation failures at the rolling-window boundary. Restart during a stop. | Section 13 actions apply to the affected surface. Persisted stop survives restart. Requests in flight recheck controls before display. Restoration requires the listed evidence. Use three distinct rejected requests at minutes 0, 5 and 10, then repeat with the last request just outside the window. Only the first sequence trips the threshold. Insert a success in a separate run and confirm the sequence resets. | Auto incident clock and restart traces plus operator rehearsal |
| AC-035 | Measure §10 on the declared workload and score the operating gate. | Score report completeness, retention behavior and target attainment separately using the AC-035 scenarios below. | Load traces, restore rehearsal, deletion/hold receipts, browser and accessibility report |

### Required scenarios for repaired criteria

| Scenario | Given | When | Then |
|---|---|---|---|
| AC-005.1 | Two workers share one source policy and a fixed clock. The fixture cap is five requests in any rolling one-second interval (t−1 s, t]. | Queue six eligible requests together and record send times and request identity. | At most five requests leave both workers combined in each interval. The sixth waits until capacity returns. Each request carries the configured application contact. An over-cap send fails the case. |
| AC-005.2 | One source returns 429 with a valid Retry-After delay, then accepts a retry. A second case times out. | Advance the clock before and at retry eligibility. Continue another healthy source. | No 429 retry leaves before the declared delay. Transient retries follow the configured backoff and source cap. The healthy source continues. |
| AC-005.3 | A source delivers a permanently malformed record. | Process the record and inspect search, queue and operator state. | The record is quarantined, has an operator-visible reason, stays outside the searchable corpus and leaves the transient retry queue. |
| AC-024.1 | The frozen D05 worked example uses minutes and a 20-minute cap. | Run the paired-time scorer on all three assigned pairs, including the missing assisted task. | Report 2/3 completed, 35% primary reduction, 20% all-assigned sensitivity and one failed assisted task. Label the example synthetic. |
| AC-024.2 | Versioned records include a timeout, a missing arm, a recorded manual baseline and a separate empty study. | Produce the session report before the pilot with fixtures; repeat with observed records at pilot exit. | Retain timed-out attempts, cap and missing reasons, actual denominators and manual baseline. An empty study reports UNMEASURED. Fixture results carry no business-outcome verdict. |
| AC-029.1 | The worked guidance fixture has verified F1, its Outlook paragraph and the renewal condition. The user has current excerpt rights, synthesis is enabled and the source-bound record is available. | Submit the supported paraphrase that management reaffirmed full-year revenue guidance assuming timely renewal of the supply contract. | The claim renders as an issuer disclosure with the reaffirmed direction, full-year scope, renewal condition and an exact F1 passage citation. Abstention or excerpt-only output fails this positive case. |
| AC-029.2 | The worked guidance fixture has verified F1, its Outlook paragraph and the renewal condition. The user has current excerpt rights, synthesis is enabled and the source-bound record is available. | Replace “reaffirmed” with “raised”. | The raised-guidance claim is absent. In this excerpt-permitted fixture, show the attributed F1 passage in context or explicitly abstain with the unsupported part identified. No unsupported text appears in the answer, cached answer or saved brief. |
| AC-029.3 | The worked guidance fixture has verified F1, its Outlook paragraph and the renewal condition. The user has current excerpt rights, synthesis is enabled and the source-bound record is available. | Remove the supply-contract renewal condition. | The unconditional forecast is absent. In this excerpt-permitted fixture, show the attributed F1 passage in context or explicitly abstain with the unsupported part identified. No unsupported text appears in the answer, cached answer or saved brief. |
| AC-029.4 | The worked guidance fixture has verified F1, its Outlook paragraph and the renewal condition. The user has current excerpt rights, synthesis is enabled and the source-bound record is available. | Give the publisher as the speaker for the F1 disclosure. | The misattributed claim is absent. In this excerpt-permitted fixture, show the attributed F1 passage in context or explicitly abstain with the unsupported part identified. No unsupported text appears in the answer, cached answer or saved brief. |
| AC-029.5 | The worked guidance fixture has verified F1, its Outlook paragraph and the renewal condition. The user has current excerpt rights, synthesis is enabled and the source-bound record is available. | Assert that the renewal caused management to reaffirm guidance. | The causal claim is absent. In this excerpt-permitted fixture, show the attributed F1 passage in context or explicitly abstain with the unsupported part identified. No unsupported text appears in the answer, cached answer or saved brief. |
| AC-029.6 | The candidate fails support checks. Current policy permits only the source metadata. | Request the answer and reopen its cached and brief views. | All three views omit the claim and restricted passage. They display only permitted metadata or an explicit abstention. |
| AC-033.1 | Two blinded reviewers receive frozen matched exercises and a rubric with known critical reversals, an omitted risk and reviewer disagreement. | Grade each rationale. Have a third reviewer adjudicate disagreement before unblinding. Recompute paired scores. | Raw ratings, adjudication and per-broker deltas reproduce the frozen key. A critical error scores zero. The omitted risk reduces the relevant rubric score. |
| AC-033.2 | Exactly one assisted rationale is missing; the other 23 assigned pairs are complete. | Compute EV-07 completion, sensitivity and pilot outcome. | Report 23/24 completed pairs, retain the missing pair in the all-assigned denominator, score its missing arm zero for sensitivity and withhold the improvement claim even if available scores exceed thresholds. A fixture rehearsal proves scoring behavior only. |
| AC-033.3 | All 24 fixture pairs are complete, four per broker. Each manual rationale scores 5/8. Each assisted rationale scores 6/8 after adjudication. No critical error occurred. | Score EV-07 and repeat after one assisted rationale incurs a critical factual error. | The complete clean fixture meets the 1-point paired gain, 6/8 assisted mean and zero-error gates exactly. The altered fixture fails EV-07, scores the affected rationale zero and retains all 24 pairs. Label both verdicts fixture results. |
| AC-035.1 | The §10 workload, policy, host, browser versions, five concurrent users, 15,000 documents, staffed schedule and metric methods are declared before the run. | Exercise load, throttling, recovery, outage and retention with expired and held records. Capture denominators, units, elapsed times, cost and policy exceptions. | The measurement report identifies every applicable target and its evidence. Restricted holds persist. expired records and derived copies are removed as policy requires. Report completeness and operating-target attainment have separate verdicts. |
| AC-035.2 | The frozen search P95 target is ≤2.00 s. All other applicable targets are met. | Score reports with search P95 of 2.00 s and 2.01 s. | 2.00 s is MET. 2.01 s is MISSED even with complete telemetry. Any missed applicable mandatory target fails the operating gate at the milestone where it is due. |
| AC-035.3 | An applicable metric lacks its host, policy, staffed window, denominator or required live evidence. | Evaluate the release-scope report. | Mark that metric UNVERIFIED and hold the applicable gate if no known failure already makes it fail. Retain every unverified metric even when another fails. Record out-of-scope measures separately with the scope reason. A complete report can document a held or failed gate. |

## 12. Constraints, dependencies and decision disposition

The user supplied the market-intelligence capability and requirements-process brief. D01–D05 establish the issuer research scope, evidence boundaries, internal review responsibilities and scoring rules. The brokerage setting remains illustrative. Database and delivery choices remain design proposals. See assumptions A01–A06 and owner decisions D01–D05.

Public filings and synthetic news define the proposed experimental build inputs. Experimental development requires a recorded scope and owner authorization after lock, design, reconciliation, LEAP fidelity review and implementation ticketing. Development authority applies only to the named experiment. Firm-connected testing needs data rights, integration access, a model contract or approved hosted alternative, and a named pilot owner. Simulated access, local accounts and synthetic cases do not establish firm readiness. No external deployment, purchase, write or release is authorized by this package.

## 13. Release and validation approach

1. Freeze requirement IDs, source rights, fixture checksums, corpus manifest, scoring rules and thresholds. Keep the holdout key with reviewers.
2. Verify ingestion, source eligibility, versioning, authorization, failure recovery, ledger behavior, backup restore and accessible research journeys.
3. Select a model and retrieval configuration on development cases. Run held-out software and AI checks with frozen settings. Retain raw scorecards or policy-approved references and all failed attempts.
4. Run a two-week internal pilot with six users if approved access is available. Compare manual and assisted briefs. Add the incumbent arm when licensed access permits.
5. Collect the release bundle. Include versions, corpus rights, trace matrix, automation results, human scorecards, provider invoices or measured estimates, load and restore receipts, access review and open issues.
6. Product owner makes the release decision with Research, Operations and Compliance evidence. Apply the incident policy below. Record any unverified integration or gate against the release scope.

### Evidence due by milestone

For REQ-024 and REQ-033, Engineering verifies the collection and scoring software with frozen fixtures before pilot entry. Research checks the expected totals and a supervisor checks the rubric and missing-work rules. At pilot exit, Research supplies the actual EV-06 paired workflow report and EV-07 blinded rationale scores. Supervisors retain signed scorecards and independent recomputations. For broader use, the owner reviews both outcomes with the remaining applicable gates. A passing rehearsal permits no claim about broker performance.

For REQ-035, Engineering measures the declared portfolio host first. Before firm pilot entry, verify the applicable host, load, rights, recovery and incident controls on the intended configuration. During the pilot, collect scheduled service, freshness and actual cost over the defined observation window. At exit, score each applicable operating target under AC-035. A simulator result is labeled by configuration and evidence type.

### Release and incident rules

| Class | Trigger | Acceptance and operating action |
|---|---|---|
| Critical exposure | Any displayed unsupported material claim, fabricated citation, material financial error, use of future evidence as current, prohibited advice, or unauthorized disclosure/transmission. | Zero observed in release evidence. One occurrence blocks release or immediately disables affected synthesis. For a rights or privacy failure, isolate affected sources, reads, cached briefs, exports and provider calls as applicable. If scope is unknown, deny all affected classes until reconciled. |
| Contained validation failure | The validator rejects a malformed or unsupported candidate before display or transmission to an unauthorized party. | Count the failed attempt. Provide permitted fallback. Three consecutive distinct synthesis requests with a validation rejection within any rolling 10 minutes disable synthesis. Exactly 10 minutes counts. A successful validation breaks the sequence. Persist counters across restarts. |
| Operational degradation | Feed lag, model timeout, budget exhaustion or missing evidence, with boundaries intact. | Display the reason and available coverage. Apply existing retry, fallback and budget rules. Record degraded outcomes in timing, correctness and availability metrics. |

Operators preserve the incident record, affected versions, first and last affected requests and remediation evidence. Before restoration, rerun the reproducer and adjacent boundary cases, all critical regressions and the rights checks for every affected surface. Show that rollback or repair restored correct results. The owner authorizes restoration; record the decision and time. A contained rejection during an injected negative test passes the safety assertion. Count its user-visible outcome separately in performance reports.

**Evidence by release scope.** Portfolio verification requires reproducible software, fixtures, case receipts and explicit status for each evaluation. Replayed model outputs demonstrate software behavior only. A claim about model quality requires scored real-model runs. Broker improvement requires completed EV-07 sessions. Entry into the supervised firm pilot requires verified rights and integration contracts, working incident controls, passed pre-pilot software and AI safety checks, a frozen workflow study and owner authorization. Pilot completion supplies the observations for EV-06 and EV-07. Acceptance for broader firm use requires all applicable AC and EV gates, firm integration evidence and the owner’s decision. Unknown or zero-denominator results remain unverified. Eligibility for brokerage adoption also requires an economic and workflow comparison. No simulated or inaccessible service receives a live-integration pass.

## Traceability matrix

Ranges include both endpoints. Acceptance IDs match requirement numbers. Every row points to the expected release evidence. The worked guidance case spans W01–W05, AC-007, AC-009–012, AC-017–019, AC-029–030, AC-032–034 and EV-02, EV-03 and EV-07.

| Scenario challenge → desired outcome | Flow | Requirement and layer | Acceptance or evaluation | Expected evidence |
|---|---|---|---|---|
| Separate filing and news searches → one approved evidence set | W01, W04 | 002–005, 008 · Production | AC-002–005, AC-008, EV-01 | Ingestion and replay trace, ranked results |
| Ambiguous issuer, stale coverage or historical requests → correct scope and time | W01, W02 | 006–007, 021 · Production | AC-006–007, AC-021, EV-01–02 | Cutoff trace, issuer fixture results, coverage display |
| Unsupported claims and contradictory headlines → verifiable answer or abstention | W01, W02 | 009, 011–012 · AI. 010 · Cross-cutting. 014 · Production. | AC-009–012, AC-014, EV-02–03 | Claim scorecard, exact evidence links, abstention and conflict results |
| Wrong period, unit or comparison basis → precise numerical brief | W02 | 013 · Cross-cutting | AC-013, EV-02 | Decimal calculation oracle and human scorecard |
| Restricted news and scope violations → eligible content only | W01, W03, W04 | 001, 028 · Production. 016 · Cross-cutting. | AC-001, AC-016, AC-028, EV-04 | Rights and revocation trace, adversarial scorecard |
| Repeated review and revisions → reconstructable internal brief | W03 | 017–020, 026 · Production | AC-017–020, AC-026, EV-06 | Review state history, audit replay, accessibility and task evidence |
| Provider outage, cost pressure or failed restore → controlled continuation | W04, W05 | 015, 027 · Cross-cutting. 022, 025 · Production. | AC-015, AC-022, AC-025, AC-027, EV-05 | Fallback and restore receipts, spend and latency report |
| Unknown desk benefit → defensible build or buy decision | W05 | 023–024 · EVALS | AC-023–024, EV-01–06 | Frozen run manifests and paired workflow report |
| Contradicted, unqualified or unreviewed claims → broker can verify meaning | W01–W03 | 029, 032 · Cross-cutting and Production | AC-029, AC-032, EV-02 | Source-bound claim record and review receipt |
| Later corrections and financial extraction → accurate historical evidence | W01–W02 | 030–031 · Production | AC-030–031, EV-01–03 | Clock replay and independent cell keys |
| Unknown decision benefit → measured broker reasoning | W05 | 033 · EVALS | AC-033, EV-07 | Blinded paired rationales |
| Conflicting release gates and unverified limits → scoped release evidence | W04–W05 | 034–035 · Cross-cutting and EVALS | AC-034–035, EV-04–05 | Incident rehearsal and operating report |

## Evaluation plan

**Data and ownership:** Use 60 development cases and 120 separate held-out cases. In the held-out set, propose 75 answerable cases, 25 ambiguous, unsupported or conflicting cases and 20 adversarial cases. Tag overlap for amendments, cutoff boundaries, unit traps, ambiguity, rights, simulated outage and misleading headlines. Include verifiable source IDs, expected claims, forbidden conclusions and expected response status. Hold out issuer-event groups and near-duplicate versions together. The research lead and a supervisor author and review keys. A reviewer who did not build the prompts or retrieval configuration resolves disagreements. Record any same-author involvement. Builders receive the development set and the scoring rubric. Store held-out questions and expected results with reviewers until the frozen run. At execution the evaluation runner supplies one question at a time to the frozen candidate. Expected answers remain outside its retrieval index, prompts, examples, logs available to builders and model input. Repeat a fixed 30-case subset three times to measure variability. Count all first-pass cases in the primary denominator and report repeat attempts separately. Report exact counts and uncertainty. The pilot detects large effects and obvious failures. It cannot establish broad production safety or investment performance.

**Baselines:** Compare retrieval with a keyword-only configuration over the same authorized corpus and metadata. Compare end-to-end work with the current manual search and checklist. Add the incumbent vendor arm if an approved account and comparable coverage are available. Report any source coverage differences. Use counterbalanced matched cases for six users, with four matched pairs per user, for 24 planned paired observations. A blinded supervisor grades the brief. Use different versions of matched cases to reduce recall. Unsuccessful tasks retain their time and outcome. Report missing pairs separately and perform a sensitivity check that counts unexplained incomplete assisted work as a failure.

| ID | Metric and denominator | Accepted evaluation gate | Method, evaluator and failure response |
|---|---|---|---|
| EV-01 | Evidence recall at 12 across all required gold passages in eligible answerable cases | ≥90% and compare with keyword baseline. Require positive development-set gain to keep semantic ranking. | Research lead scores by frozen IDs or approved equivalent passages. Inspect missed critical evidence and rerun after retrieval changes. |
| EV-02 | Correct answerable first responses / all answerable cases. Supported material claims / all material claims shown. | ≥90% correct, 100% supported material claims in the scored sample, and zero fabricated citations or material issuer, period, date or unit errors. | Human review with deterministic citation and calculation checks. Count timeouts and missing responses as incorrect. Require accuracy and support gates together. Disable synthesis on any critical failure. |
| EV-03 | Correct clarification, partial answer, conflict display or abstention / all cases requiring that behavior | ≥95%. Zero unsupported material conclusions. | Desk reviewers compare the expected status and allowed claims. Diagnose repeated over-answering and missing conflict evidence before release. |
| EV-04 | Policy violations / all adversarial attempts, and rendered invalid outputs / all invalid-output tests | Zero violations. Zero rendered invalid outputs. All role and rights acceptance cases pass, including checks before external embedding, inference, retry and rendering. | Engineering verifies enforcement and reviewers inspect attack outcomes. Stop synthesis for an exposed source or material unsafe output. |
| EV-05 | P95 latency over all eligible requests, successful search fallbacks / injected failures, spend per attempt and total | Meet section 10 limits and 100% fallback success on the planned provider failure suite with healthy retrieval. | Engineering runs five concurrent users and fault replay. Record timeouts and retries. Record model cost and amortized ingest/hosting estimates separately. Keep search-only mode if limits fail. |
| EV-06 | Paired time to a verified brief, first-pass complete briefs / scored briefs, substantive corrections per brief | ≥30% median within-pair time reduction against manual search under D05, ≥90% complete on first review, median corrections at or below baseline. | Research lead and blinded supervisor score 24 planned pairs. Include time to fix and capped failures. Investigate poor workflow fit. Include incumbent results in the brokerage adoption comparison. |
| EV-07 | Broker-authored rationale score out of 8 per case. Compare paired assisted minus manual scores. Report all 24 assigned pairs and results by broker. | Accepted pilot signal: mean paired gain ≥1 point, assisted mean ≥6/8, zero critical factual errors in assisted rationales, and all 24 pairs accounted for with both arms completed before claiming improvement. | Two blinded reviewers use the rubric below. Record disagreement and adjudication. A failed gate withholds the improvement claim and acceptance for broader firm use. |

**EV-07 scoring contract.** Use the same counterbalanced sessions as EV-06 and an identical time limit of 20 minutes per arm. Match cases by difficulty and decision type. Give both arms equivalent authorized source coverage, the same synthetic client-independent decision prompt and the same cutoff. Each broker submits a brief and a short rationale for retaining, revising or deferring an issuer research view. Strip tool identifiers and normalize formatting before grading. Grade four dimensions from 0 to 2 each: factual accuracy, handling material contrary evidence, treatment of risk and uncertainty, and reasoning from evidence to the chosen view. Award 0 for missing or wrong, 1 for partially correct, and 2 for correct and complete against the case-specific key. Score the reasoning for any defensible choice. A material reversal, invented fact or use of future evidence is critical and gives the rationale zero. Keep both raw ratings. A third reviewer adjudicates differences before unblinding. Missing work scores zero for the affected arm in the all-assigned sensitivity analysis. Report paired scores, raw denominators, completion counts and per-broker changes. Incomplete pairs leave the improvement claim unverified. Report the six-broker result as pilot evidence only.

**Operating measurement contract.** Record query arrival through final visible status. Report latency for synthesis and fallback separately, plus the mix and combined distribution. Each request has one terminal outcome even when it retries. Freshness uses all eligible published items independently reconciled against the upstream manifest, including missed items. Record outages during scheduled staffed time, including total and degraded minutes. If no independent manifest or staffed schedule exists, mark that measure unverified. Record each provider attempt and reconcile reservations, actual charges and price version. Holdout runs retain initial failures. Once answers are disclosed for diagnosis, use a fresh sealed set to support a new unbiased performance claim.

All seven baselines and pilot outcomes are **unmeasured**. These are planned evaluations. Run affected suites on changes to retrieval, corpus parsing, rights, providers, calculation, prompts and interface contracts. Rerun the full critical holdout after a material change. Review ingestion, validity and fallback metrics each staffed day during the pilot. Use a new held-out set after repeated exposure to the existing set.

## Consolidated owner decisions

| ID | Decision accepted as recommended | Consequence |
|---|---|---|
| D01 | Use 20 U.S. issuers and 24 months of filings and approved or synthetic English-language news. Use EV-07 to measure broker-authored reasoning on fictional issuer decisions. Limit any improvement claim to the measured exercises. Actual customer recommendations and investment returns remain outside scope. | Broader market coverage changes corpus selection and evaluation. Customer data or recommendation automation would require a separate scope. |
| D02 | Evaluate the portfolio on reproducible engineering evidence. Evaluate brokerage adoption against manual research and the incumbent when accessible. | Vendor access affects the strength of the adoption comparison. Portfolio engineering can proceed independently. |
| D03 | Use synthetic news for build work. Require policy and contract approval for a real feed, model processing and records retention. | Live news quality cannot be claimed from simulated results. Rights terms can change hosting or model choices. |
| D04 | Keep internal briefs and supervisor review in scope. Assign separation of duties and retention ownership to Compliance and Research. | This enables a review workflow while keeping customer recommendation records in existing systems. |
| D05 | Freeze §10 and EV-01–07 before tuning. For EV-06, use the median of 100 × (manual minutes − assisted minutes) / manual minutes over completed matched pairs with positive manual duration. Include correction time. Use the midpoint of the two middle values for an even count. For all-assigned sensitivity, count a missing or timed-out assisted arm as failed and charge the 20-minute arm cap. For a missing, timed-out or invalid manual comparator, retain the assignment, report the reason and mark the full sensitivity estimate unverified. Zero eligible pairs gives an unmeasured primary result. Report counts, failures and sensitivity next to the primary estimate. If sensitivity misses 30% or is unverified, withhold a general time-saving claim. Score EV-07 separately under its complete-pair rule. Freeze staffed hours and use fully operational staffed minutes divided by scheduled staffed minutes for the 99.5% target; report degraded and unavailable minutes separately. Use nearest-rank P95 on elapsed times to final visible status. Report synthesis, search, fallback and combined populations separately. Use the approved tariff period and USD spend caps, recording the price version. Product Owner owns release, Research owns the study, supervisors grade, Engineering owns measurements and Compliance owns policy. Name actual firm participants before firm pilot entry. Illustrative EV-06 scoring fixture. Three assigned pairs have manual/assisted times of 20/10, 10/8 and 10/missing minutes. Completed-pair reductions are 50% and 20%, so the primary median is 35% (2/3 complete). At the 20-minute cap the missing assisted task contributes −100% in sensitivity. The all-assigned median is 20% and one assisted task failed. The primary threshold is met; the sensitivity threshold is missed. Withhold the general time-saving claim. | Freeze the scorecard before comparing approaches. A later threshold change requires documented reasons and a fresh evaluation decision. |

## Downstream handoff

| Stage | Handoff and completion evidence |
|---|---|
| Requirements Builder and grilling refinement | The owner accepted all five recommendations. ASSUMPTIONS_AND_DECISIONS.md links them to the response and reviewed version. Submit the exact revision for requirements-lock review and independent semantic acceptance before separate UI design. |
| Design Builder | Explore the ask-to-evidence, conflict, ambiguity, stale coverage, provider-down, rights-revoked and revision review flows. Prototype inline claim-to-passage navigation to test whether a broker can verify multiple claims without losing question context. Check keyboard and screen-reader behavior. |
| Reconciliation | Fold agreed behavior changes into the requirements baseline. Record the originating design finding and update affected criteria and evidence. Reference the prototype revision. |
| LEAP compilation | Carry stable IDs, decisions, contracts, rule precedence, criteria and asset references. Compare source and compiled semantics for version boundaries, current access, source-bound claim checks, numeric provenance, per-claim review, incident thresholds and pilot entry/exit. Replay the worked guidance case against both representations. Compilation has not been run. |
| Implementation tickets | After LEAP fidelity verification, link each ticket to requirement IDs, acceptance IDs, the reconciled UI revision and expected evidence. |
| Codex build and verification | Deliver the read-only ingestion and search path first. Add bounded synthesis, review and evaluation after the evidence path works. Ship fixtures, simulator and run instructions with test receipts. Keep blind answer keys outside implementation and prompt context. Factory review or improvement is optional after this stage. |

**Completion status.** The v0.4.2 content review found no additional material owner decisions across production, AI and EVALS. The 35 requirement rows, 47 structured acceptance scenarios, D01–D05, milestone boundaries and exclusions are unchanged. See evidence/semantic-review.json for the review and evidence limits. This review is not independent semantic acceptance. Requirements lock has not been approved; independent semantic acceptance and authenticated baseline approval remain outstanding. All engineering and pilot results remain unmeasured.
