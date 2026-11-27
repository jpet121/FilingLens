# Experimental development milestone — proposed ticket plan

Scope: local browser application, PostgreSQL, recorded public filings, project-authored synthetic news, seeded accounts and replayed model outputs. No paid/live providers, firm integration, release, external deployment, exports, desktop packaging or optional extensions.

Local tracker: one file per ticket under `.scratch/experimental/issues`, labels `ready-for-agent`, `in-progress`, `done`, `blocked`. No external issue publication.

All original acceptance criteria and numerical thresholds remain unchanged. Each requirement is a production implementation obligation at this milestone; later live/human observations remain separately due. A fixture pass establishes only the tested software behavior.

1. **Authorized filing research** — blocked by: None. Ingest recorded filing bytes atomically, resolve dated issuer identities, search eligible passages, and inspect exact evidence through authenticated JSON and browser views.
   Requirements: REQ-001, REQ-002, REQ-004, REQ-006, REQ-007, REQ-008, REQ-014, REQ-020. Acceptance: AC-001, AC-002, AC-004, AC-006, AC-007, AC-008, AC-014, AC-020.

2. **News lineage and resilient ingestion** — blocked by: T01. Ingest synthetic news versions, reproduce full/reduced archive cutoffs, show coverage, enforce aggregate pacing, Retry-After and permanent quarantine.
   Requirements: REQ-003, REQ-005, REQ-021, REQ-030. Acceptance: AC-003, AC-005.1, AC-005.2, AC-005.3, AC-021, AC-030.

3. **Supported answers and safe fallback** — blocked by: T01, T02. Validate replayed structured claims against independent source-bound records, preserve qualifiers and conflicts, and reject instructions, sensitive inputs and unsupported variants.
   Requirements: REQ-009, REQ-010, REQ-011, REQ-012, REQ-016, REQ-029. Acceptance: AC-009, AC-010, AC-011, AC-012, AC-016, AC-029.1, AC-029.2, AC-029.3, AC-029.4, AC-029.5, AC-029.6.

4. **Exact financial comparisons** — blocked by: T01, T03. Parse raw filing tables and show exact compatible operands, delta and percentage with both cell locators; withhold unsafe comparisons.
   Requirements: REQ-013, REQ-031. Acceptance: AC-013, AC-031.

5. **Verified immutable briefs** — blocked by: T03, T04. Save distinct research snapshots, inspect and explicitly confirm each material claim, and create fresh revisions for correction without carrying confirmations.
   Requirements: REQ-017, REQ-032. Acceptance: AC-017, AC-032.

6. **Scoped supervisor review** — blocked by: T05. Submit fully verified revisions, accept or return once with actor separation and concurrency protection, and preserve history when acceptance is superseded.
   Requirements: REQ-018, REQ-019. Acceptance: AC-018, AC-019.

7. **Provider limits and incident controls** — blocked by: T03. Enforce attempt budgets and one deadline with allowed retry, preserve search fallback, persist distinct-request incident stops, and require bound Owner restoration evidence.
   Requirements: REQ-015, REQ-022, REQ-027, REQ-034. Acceptance: AC-015, AC-022, AC-027, AC-034.

8. **Rights, holds and backup recovery** — blocked by: T02, T06, T07. Recheck current rights on every projection and replay, apply approved administrative controls and holds, and restore in maintenance with external revocation replay before reopening.
   Requirements: REQ-001, REQ-020, REQ-025, REQ-028. Acceptance: AC-001, AC-020, AC-025, AC-028.

9. **Frozen evaluations and operating evidence** — blocked by: T04, T06, T07, T08. Run versioned evaluation and scoring CLIs, retain failures and all denominators, expose safe reports, and separate fixture scoring from observed benefit and target attainment.
   Requirements: REQ-023, REQ-024, REQ-033, REQ-035. Acceptance: AC-023, AC-024.1, AC-024.2, AC-033.1, AC-033.2, AC-033.3, AC-035.1, AC-035.2, AC-035.3.

10. **Accessible journeys and milestone verification** — blocked by: T01, T02, T03, T04, T05, T06, T07, T08, T09. Exercise real research, modal, review and operations journeys in Chrome and Edge, keyboard/reflow/error paths, load and restore; record manual or unavailable checks honestly.
   Requirements: REQ-026, REQ-035. Acceptance: AC-026, AC-035.1, AC-035.2, AC-035.3.

11. **Review, repair and reproducible delivery** — blocked by: T10. Run the installed two-axis code-review skill against the agreed fixed point, repair findings, rerun affected checks and package source, setup, fixtures and the evidence ledger.
   Requirements: REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007, REQ-008, REQ-009, REQ-010, REQ-011, REQ-012, REQ-013, REQ-014, REQ-015, REQ-016, REQ-017, REQ-018, REQ-019, REQ-020, REQ-021, REQ-022, REQ-023, REQ-024, REQ-025, REQ-026, REQ-027, REQ-028, REQ-029, REQ-030, REQ-031, REQ-032, REQ-033, REQ-034, REQ-035. Acceptance: AC-001, AC-002, AC-003, AC-004, AC-005.1, AC-005.2, AC-005.3, AC-006, AC-007, AC-008, AC-009, AC-010, AC-011, AC-012, AC-013, AC-014, AC-015, AC-016, AC-017, AC-018, AC-019, AC-020, AC-021, AC-022, AC-023, AC-024.1, AC-024.2, AC-025, AC-026, AC-027, AC-028, AC-029.1, AC-029.2, AC-029.3, AC-029.4, AC-029.5, AC-029.6, AC-030, AC-031, AC-032, AC-033.1, AC-033.2, AC-033.3, AC-034, AC-035.1, AC-035.2, AC-035.3.

## Approved TDD seams and review point

- Authenticated HTTP API and shared browser actions: authorization, validation, exact source projection, review transitions, failure recovery; does not prove native focus or real provider quality.
- Public ingestion/administration/recovery CLI with PostgreSQL and independent external ledger: atomic ingestion, current policy, rate limits, holds and restore; does not prove firm integration or infrastructure certification.
- Public parser and evaluation CLI on raw HTML and frozen JSON fixtures: numeric provenance, scoring, thresholds and manifest rejection; does not prove blinded human labels or pilot outcomes.
- Running application in Chrome and Edge: keyboard, dialog, error, review and reflow behavior; automated checks do not substitute for screen-reader task evidence.

Approved code-review fixed point: `input-baseline`, the initial commit containing frozen inputs and workflow records before application code.

Later obligations: real rights/feed/model contracts; sealed independently authored holdout; real-model grading; firm identity/integration; signed human/assistive-technology evidence; full 20-issuer/24-month corpus; operating observations; EV-06/EV-07 actual pilot outcomes; adoption comparison and owner acceptance/release. These are not marked passed by replay.
