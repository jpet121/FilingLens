-- =============================================================================
-- FilingLens Minimal PostgreSQL 16+ Data Model & Concurrency Invariants
-- Aligned Baseline: FilingLens v0.4.2 content / v0.4.3 Approval Record
-- Status: Reference architecture DDL for Design & Reconciliation (not deployed)
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;
-- Optional: Enable pgvector ONLY if EV-01 proves positive dev-set gain over FTS
-- CREATE EXTENSION IF NOT EXISTS vector;

-- -----------------------------------------------------------------------------
-- 1. Identity, Roles & Granular Source Rights (REQ-001, REQ-028, Rule 6-7)
-- -----------------------------------------------------------------------------
CREATE TABLE users_roles (
    user_id         TEXT PRIMARY KEY,
    role            TEXT NOT NULL CHECK (role IN ('analyst', 'supervisor', 'operator', 'compliance', 'owner')),
    review_scope    TEXT NOT NULL DEFAULT 'default',
    entitled_groups TEXT[] NOT NULL DEFAULT '{}',
    active          BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE rights_policies (
    rights_policy_id    TEXT PRIMARY KEY,
    provider_id         TEXT NOT NULL,
    entitlement_group   TEXT NOT NULL,
    can_index           BOOLEAN NOT NULL DEFAULT FALSE,
    can_embed           BOOLEAN NOT NULL DEFAULT FALSE,
    can_send_to_llm     BOOLEAN NOT NULL DEFAULT FALSE,
    can_display_excerpt BOOLEAN NOT NULL DEFAULT FALSE,
    retention_days      INTEGER NOT NULL CHECK (retention_days > 0),
    legal_hold          BOOLEAN NOT NULL DEFAULT FALSE,
    revoked_at          TIMESTAMPTZ,
    revocation_reason   TEXT,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- INVARIANT (AC-025): Every revocation/legal_hold update MUST be written
-- synchronously to an external append-only revocation ledger outside the
-- PostgreSQL backup domain before returning 200 to the caller.

-- -----------------------------------------------------------------------------
-- 2. Issuer Registry & Dated Aliases (REQ-006, Rule 1)
-- -----------------------------------------------------------------------------
CREATE TABLE issuers (
    issuer_id        TEXT PRIMARY KEY,
    cik              CHAR(10) NOT NULL UNIQUE,
    legal_name       TEXT NOT NULL,
    registry_version TEXT NOT NULL
);

CREATE TABLE issuer_aliases (
    alias_id       BIGSERIAL PRIMARY KEY,
    issuer_id      TEXT NOT NULL REFERENCES issuers(issuer_id),
    alias_text     TEXT NOT NULL,
    alias_type     TEXT NOT NULL CHECK (alias_type IN ('ticker', 'name', 'former_name')),
    effective_from TIMESTAMPTZ NOT NULL,
    effective_to   TIMESTAMPTZ, -- NULL means currently active
    CHECK (effective_to IS NULL OR effective_to > effective_from)
);
CREATE INDEX idx_issuer_aliases_lookup ON issuer_aliases (LOWER(alias_text), effective_from, effective_to);

-- -----------------------------------------------------------------------------
-- 3. Immutable Source Versions, Section-Scoped Bi-Temporal Intervals & Passages
--    (REQ-002, REQ-003, REQ-004, REQ-007, REQ-008, REQ-030, Rules 2, 3, 8)
-- -----------------------------------------------------------------------------
CREATE TABLE source_versions (
    source_version_id    TEXT PRIMARY KEY,
    provider_id          TEXT NOT NULL,
    logical_doc_id       TEXT NOT NULL,
    section_scope        TEXT NOT NULL DEFAULT 'FULL', -- Filing item/section for Rule 3 amendments
    source_kind          TEXT NOT NULL CHECK (source_kind IN ('filing', 'news')),
    form_or_category     TEXT NOT NULL,                -- e.g., 10-K, 10-Q, 8-K, 10-K/A, news_article
    external_id          TEXT NOT NULL,                -- SEC accession or news item ID
    issuer_ids           TEXT[] NOT NULL,
    rights_policy_id     TEXT NOT NULL REFERENCES rights_policies(rights_policy_id),
    content_available    BOOLEAN NOT NULL DEFAULT TRUE, -- FALSE = missing-bytes tombstone (AC-030)
    content_sha256       CHAR(64),                      -- NULL only when content_available = FALSE
    raw_locator          TEXT,
    published_or_acc_at  TIMESTAMPTZ,
    verified_available_at TIMESTAMPTZ,                  -- Strict cutoff eligibility instant
    observed_at          TIMESTAMPTZ NOT NULL,
    ingested_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    availability_precision TEXT NOT NULL CHECK (availability_precision IN ('exact_signed', 'immutable_capture', 'unverified')),
    proof_ref            TEXT,
    predecessor_id       TEXT REFERENCES source_versions(source_version_id),
    successor_id         TEXT REFERENCES source_versions(source_version_id),
    successor_available_at TIMESTAMPTZ,
    is_live_source       BOOLEAN NOT NULL DEFAULT FALSE,
    parser_version       TEXT NOT NULL,
    CHECK (content_available = FALSE OR content_sha256 IS NOT NULL),
    UNIQUE (provider_id, external_id, section_scope, content_sha256)
);
CREATE INDEX idx_sv_bitemporal ON source_versions (rights_policy_id, verified_available_at, successor_available_at);

CREATE TABLE passages (
    passage_id        TEXT PRIMARY KEY,
    source_version_id TEXT NOT NULL REFERENCES source_versions(source_version_id),
    item_section      TEXT NOT NULL,
    char_start        INTEGER NOT NULL CHECK (char_start >= 0),
    char_end          INTEGER NOT NULL CHECK (char_end > char_start),
    normalized_text   TEXT NOT NULL,
    source_locator    TEXT NOT NULL,
    parser_version    TEXT NOT NULL,
    tsv               TSVECTOR GENERATED ALWAYS AS (to_tsvector('english', normalized_text)) STORED
);
CREATE INDEX idx_passages_tsv ON passages USING GIN (tsv);
CREATE INDEX idx_passages_sv ON passages (source_version_id);

-- -----------------------------------------------------------------------------
-- 4. Grounded Financial Cells & Source-Bound Canonical Claims
--    (REQ-013, REQ-029, REQ-031, Rules 5, 9, 10)
-- -----------------------------------------------------------------------------
CREATE TABLE financial_cells (
    cell_id            TEXT PRIMARY KEY,
    source_version_id  TEXT NOT NULL REFERENCES source_versions(source_version_id),
    issuer_id          TEXT NOT NULL REFERENCES issuers(issuer_id),
    source_digest      CHAR(64) NOT NULL,
    exhibit_or_item    TEXT NOT NULL,
    table_id           TEXT NOT NULL,
    cell_ref           TEXT NOT NULL,
    row_label          TEXT NOT NULL,
    header_path        TEXT NOT NULL,
    metric_id          TEXT NOT NULL,
    period_start       DATE NOT NULL,
    period_end         DATE NOT NULL,
    currency           CHAR(3) NOT NULL,
    unit_scale         TEXT NOT NULL,
    presentation_basis TEXT NOT NULL,
    footnote_ref       TEXT,
    conflicting_footnote BOOLEAN NOT NULL DEFAULT FALSE,
    original_text      TEXT NOT NULL,
    normalized_decimal NUMERIC NOT NULL,
    extraction_version TEXT NOT NULL
);

CREATE TABLE canonical_claims (
    canonical_claim_id TEXT PRIMARY KEY,
    source_version_id  TEXT NOT NULL REFERENCES source_versions(source_version_id),
    passage_id         TEXT REFERENCES passages(passage_id),
    cell_id            TEXT REFERENCES financial_cells(cell_id),
    issuer_id          TEXT NOT NULL REFERENCES issuers(issuer_id),
    claim_type         TEXT NOT NULL CHECK (claim_type IN ('issuer_disclosure', 'publisher_report')),
    speaker            TEXT NOT NULL,
    topic_key          TEXT NOT NULL,
    direction          TEXT NOT NULL,
    time_scope         TEXT NOT NULL,
    polarity           TEXT NOT NULL,
    qualifiers         JSONB NOT NULL DEFAULT '[]'::jsonb,
    provenance_method  TEXT NOT NULL CHECK (provenance_method IN ('deterministic_rule', 'curator_verified')),
    rule_version       TEXT NOT NULL,
    CHECK (passage_id IS NOT NULL OR cell_id IS NOT NULL)
);

-- -----------------------------------------------------------------------------
-- 5. Immutable Brief Revisions, Claim Verifications & Supervisor Reviews
--    (REQ-017, REQ-018, REQ-019, REQ-032, Rule 6)
-- -----------------------------------------------------------------------------
CREATE TABLE brief_revisions (
    brief_id           TEXT NOT NULL,
    revision_no        INTEGER NOT NULL CHECK (revision_no >= 1),
    author_id          TEXT NOT NULL REFERENCES users_roles(user_id),
    review_scope       TEXT NOT NULL,
    status             TEXT NOT NULL CHECK (status IN ('draft', 'submitted', 'accepted', 'returned', 'superseded')),
    question_text      TEXT NOT NULL,
    cutoff_utc         TIMESTAMPTZ NOT NULL,
    display_timezone   TEXT NOT NULL,
    answer_payload     JSONB NOT NULL,
    cited_version_ids  TEXT[] NOT NULL,
    evidence_hashes    JSONB NOT NULL,
    superseded_reason  TEXT,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (brief_id, revision_no)
);
CREATE INDEX idx_brief_cited_versions ON brief_revisions USING GIN (cited_version_ids);

CREATE TABLE claim_verifications (
    brief_id        TEXT NOT NULL,
    revision_no     INTEGER NOT NULL,
    claim_id        TEXT NOT NULL,
    evidence_hash   CHAR(64) NOT NULL,
    actor_id        TEXT NOT NULL REFERENCES users_roles(user_id),
    disposition     TEXT NOT NULL CHECK (disposition IN ('confirmed', 'corrected')),
    verified_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (brief_id, revision_no, claim_id),
    FOREIGN KEY (brief_id, revision_no) REFERENCES brief_revisions(brief_id, revision_no)
);

CREATE TABLE review_decisions (
    decision_id     TEXT PRIMARY KEY,
    brief_id        TEXT NOT NULL,
    revision_no     INTEGER NOT NULL,
    author_id       TEXT NOT NULL,
    reviewer_id     TEXT NOT NULL REFERENCES users_roles(user_id),
    decision        TEXT NOT NULL CHECK (decision IN ('accepted', 'returned')),
    reason          TEXT,
    decided_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (brief_id, revision_no), -- Only one final supervisor decision per submitted revision
    CHECK (reviewer_id <> author_id), -- Blocks self-review at DB level (AC-018)
    CHECK (decision <> 'returned' OR (reason IS NOT NULL AND length(trim(reason)) > 0)),
    FOREIGN KEY (brief_id, revision_no) REFERENCES brief_revisions(brief_id, revision_no)
);

-- -----------------------------------------------------------------------------
-- 6. Operations, Rate Limit, Spend Ledger, Kill-Switch, Idempotency & Audit
--    (REQ-005, REQ-020, REQ-022, REQ-027, REQ-034)
-- -----------------------------------------------------------------------------
CREATE TABLE ingest_jobs (
    job_id           BIGSERIAL PRIMARY KEY,
    source_policy_id TEXT NOT NULL,
    payload_ref      TEXT NOT NULL,
    status           TEXT NOT NULL CHECK (status IN ('queued', 'in_progress', 'completed', 'quarantined')),
    attempt_count    INTEGER NOT NULL DEFAULT 0,
    next_eligible_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    quarantine_reason TEXT,
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE rate_limit_events (
    event_id         BIGSERIAL PRIMARY KEY,
    source_policy_id TEXT NOT NULL,
    sent_at          TIMESTAMPTZ NOT NULL
);
CREATE INDEX idx_rle_policy_time ON rate_limit_events (source_policy_id, sent_at DESC);
-- CONCURRENCY PATTERN (AC-005.1):
-- BEGIN;
--   PERFORM pg_advisory_xact_lock(hashtext(:source_policy_id));
--   SELECT COUNT(*) FROM rate_limit_events
--    WHERE source_policy_id = :source_policy_id
--      AND sent_at > :now_utc - INTERVAL '1 second'
--      AND sent_at <= :now_utc;
--   -- If count < 5: INSERT INTO rate_limit_events ...; COMMIT; then send HTTP.
--   -- Else: ROLLBACK and requeue.

CREATE TABLE budget_periods (
    period_key        TEXT PRIMARY KEY, -- e.g., '2026-11'
    monthly_cap_usd   NUMERIC(10,4) NOT NULL DEFAULT 100.0000,
    per_req_cap_usd   NUMERIC(10,4) NOT NULL DEFAULT 0.0500,
    price_version     TEXT NOT NULL,
    reserved_usd      NUMERIC(10,4) NOT NULL DEFAULT 0.0000,
    settled_usd       NUMERIC(10,4) NOT NULL DEFAULT 0.0000,
    CHECK (reserved_usd + settled_usd <= monthly_cap_usd)
);

CREATE TABLE spend_ledger (
    reservation_id    TEXT PRIMARY KEY,
    period_key        TEXT NOT NULL REFERENCES budget_periods(period_key),
    request_id        TEXT NOT NULL UNIQUE,
    cost_category     TEXT NOT NULL CHECK (cost_category IN ('query_inference_and_embed', 'backfill_embed')),
    reserved_usd      NUMERIC(10,4) NOT NULL,
    actual_usd        NUMERIC(10,4),
    thinking_tokens   INTEGER NOT NULL DEFAULT 0,
    visible_out_tokens INTEGER NOT NULL DEFAULT 0,
    input_tokens      INTEGER NOT NULL DEFAULT 0,
    status            TEXT NOT NULL CHECK (status IN ('reserved', 'settled', 'released', 'expired')),
    expires_at        TIMESTAMPTZ NOT NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- CONCURRENCY PATTERN (AC-027): Lock budget_periods row with SELECT ... FOR UPDATE
-- before inserting reservation; settle actual_usd on terminal outcome.

CREATE TABLE system_controls (
    control_id              TEXT PRIMARY KEY DEFAULT 'global',
    synthesis_enabled       BOOLEAN NOT NULL DEFAULT TRUE,
    disable_reason          TEXT,
    recent_validation_fails JSONB NOT NULL DEFAULT '[]'::jsonb, -- Ordered list of up to 3 {request_id, ts_utc}
    updated_by              TEXT NOT NULL,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- CONCURRENCY PATTERN (AC-034): Serialize all synthesis validation outcomes via
-- SELECT ... FOR UPDATE on control_id='global'. Success clears recent_validation_fails.
-- Failure appends distinct request_id; if 3rd consecutive failure satisfies
-- (t3 - t1) <= INTERVAL '10 minutes', set synthesis_enabled = FALSE in same TX.

CREATE TABLE idempotency_keys (
    endpoint         TEXT NOT NULL,
    idempotency_key  TEXT NOT NULL,
    payload_sha256   CHAR(64) NOT NULL,
    http_status      INTEGER NOT NULL,
    response_body    JSONB NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (endpoint, idempotency_key)
);

CREATE TABLE audit_events (
    event_id        BIGSERIAL PRIMARY KEY,
    occurred_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    actor_id        TEXT NOT NULL,
    action          TEXT NOT NULL,
    scope           TEXT NOT NULL,
    outcome         TEXT NOT NULL,
    trace_id        TEXT NOT NULL,
    config_versions JSONB NOT NULL,
    metadata        JSONB NOT NULL DEFAULT '{}'::jsonb -- IDs/hashes only; zero credentials or raw restricted text
);
