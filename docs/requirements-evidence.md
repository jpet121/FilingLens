# Requirement-to-evidence index

All rows describe local engineering evidence. Full original acceptance is not implied; see the JSON ledger for exact named tests and limitations.

| Requirement | Implemented modules | Verification files |
|---|---|---|
| REQ-001 | `filinglens/app.py`, `filinglens/research.py`, `filinglens/briefs.py` | `tests/test_research.py`, `tests/test_briefs.py`, `tests/test_controls.py`, `tests/test_recovery.py`, `tests/test_review_repairs.py`, `evidence/setup-security.json`, `evidence/http-security.json` |
| REQ-002 | `filinglens/contracts.py`, `filinglens/research.py`, `filinglens/worker.py` | `tests/test_intake_boundaries.py`, `tests/test_ingestion.py` |
| REQ-003 | `filinglens/research.py`, `filinglens/worker.py` | `tests/test_research.py`, `tests/test_claims.py`, `tests/test_recovery.py` |
| REQ-004 | `filinglens/storage.py`, `filinglens/research.py`, `filinglens/ledger.py` | `tests/test_review_repairs.py`, `tests/test_ingestion.py` |
| REQ-005 | `filinglens/worker.py`, `filinglens/background.py`, `filinglens/replay_transport.py` | `tests/test_ingestion.py` |
| REQ-006 | `filinglens/app.py`, `filinglens/administration.py`, `filinglens/contracts.py` | `tests/test_ingestion.py`, `tests/test_review_repairs.py` |
| REQ-007 | `filinglens/research.py` | `tests/test_research.py`, `tests/test_intake_boundaries.py`, `tests/test_recovery.py` |
| REQ-008 | `filinglens/research.py`, `filinglens/storage.py` | `tests/test_research.py` |
| REQ-009 | `filinglens/claims.py`, `filinglens/wire.py` | `tests/test_claims.py`, `tests/test_review_repairs.py` |
| REQ-010 | `filinglens/claims.py`, `filinglens/wire.py`, `filinglens/runner.py` | `tests/test_claims.py`, `tests/test_contract.py` |
| REQ-011 | `filinglens/claims.py` | `tests/test_claims.py`, `tests/test_boundaries.py`, `tests/test_review_repairs.py` |
| REQ-012 | `filinglens/claims.py` | `tests/test_claims.py` |
| REQ-013 | `filinglens/financial.py`, `filinglens/claims.py` | `tests/test_financial.py`, `tests/test_review_repairs.py` |
| REQ-014 | `filinglens/research.py`, `filinglens/app.py` | `tests/test_research.py`, `tests/test_financial.py`, `tests/test_recovery.py` |
| REQ-015 | `filinglens/runner.py`, `filinglens/controls.py` | `tests/test_controls.py`, `tests/test_boundaries.py` |
| REQ-016 | `filinglens/research.py`, `filinglens/claims.py` | `tests/test_claims.py` |
| REQ-017 | `filinglens/briefs.py` | `tests/test_briefs.py` |
| REQ-018 | `filinglens/briefs.py` | `tests/test_briefs.py` |
| REQ-019 | `filinglens/briefs.py`, `filinglens/research.py`, `filinglens/ledger.py` | `tests/test_briefs.py`, `tests/test_recovery.py` |
| REQ-020 | `filinglens/storage.py`, `filinglens/research.py`, `filinglens/runner.py`, `filinglens/briefs.py` | `tests/test_review_repairs.py`, `tests/test_controls.py`, `tests/test_briefs.py` |
| REQ-021 | `filinglens/research.py`, `filinglens/worker.py`, `filinglens/app.py` | `tests/test_research.py`, `tests/test_ingestion.py` |
| REQ-022 | `filinglens/controls.py`, `filinglens/runner.py` | `tests/test_controls.py`, `tests/test_boundaries.py` |
| REQ-023 | `filinglens/evaluation_runner.py`, `filinglens/evaluations.py` | `tests/test_evaluations.py` |
| REQ-024 | `filinglens/evaluations.py` | `tests/test_evaluations.py` |
| REQ-025 | `filinglens/recovery.py`, `filinglens/ledger.py` | `tests/test_recovery.py`, `tests/test_review_repairs.py` |
| REQ-026 | `filinglens/app.py`, `static/desk.js`, `static/desk.css`, `templates/desk.html`, `templates/brief.html`, `templates/results.html` | `evidence/browser/browser-results.json`, `evidence/browser/stale-response-races.json` |
| REQ-027 | `filinglens/runner.py`, `filinglens/contracts.py` | `tests/test_controls.py`, `tests/test_boundaries.py` |
| REQ-028 | `filinglens/research.py`, `filinglens/briefs.py`, `filinglens/ledger.py`, `filinglens/administration.py` | `tests/test_recovery.py`, `tests/test_administration.py`, `tests/test_review_repairs.py` |
| REQ-029 | `filinglens/claims.py` | `tests/test_claims.py` |
| REQ-030 | `filinglens/research.py` | `tests/test_research.py`, `tests/test_boundaries.py`, `tests/test_intake_boundaries.py` |
| REQ-031 | `filinglens/financial.py`, `filinglens/research.py` | `tests/test_financial.py`, `tests/test_review_repairs.py` |
| REQ-032 | `filinglens/briefs.py` | `tests/test_briefs.py` |
| REQ-033 | `filinglens/evaluations.py` | `tests/test_evaluations.py` |
| REQ-034 | `filinglens/controls.py`, `filinglens/proofs.py`, `filinglens/administration.py` | `tests/test_controls.py`, `tests/test_administration.py`, `tests/test_boundaries.py` |
| REQ-035 | `filinglens/evaluations.py`, `filinglens/load_fixture.py` | `tests/test_evaluations.py`, `tests/test_administration.py`, `evidence/operating-workload.json`, `evidence/operating-load.json` |
