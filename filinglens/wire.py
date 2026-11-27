"""Closed wire projections and discriminated terminal query outcomes."""

from typing import Annotated, Literal
from pydantic import Field, model_validator
from .contracts import Closed, SourceType

Id = Annotated[str, Field(min_length=1, max_length=128)]
Hash = Annotated[str, Field(pattern=r"^sha256:[0-9a-f]{64}$")]
DecimalString = Annotated[str, Field(pattern=r"^-?\d+(?:\.\d+)?$")]


class Cutoff(Closed):
    resolved_utc: str
    display_timezone: str


class Issuer(Closed):
    issuer_id: Id
    cik: Annotated[str, Field(pattern=r"^\d{10}$")]
    legal_name: str


class Notice(Closed):
    code: str
    message: str


class Health(Closed):
    source_id: Id
    source_type: SourceType
    mode: Literal["recorded", "synthetic", "live"]
    health: Literal["healthy", "degraded", "failed", "isolated", "unavailable"]
    lag_minutes: DecimalString | None
    data_as_of_utc: str | None


class Coverage(Closed):
    sources: list[Health]
    active_degradation: bool
    degradation_notices: list[Notice]


class Provenance(Closed):
    trace_id: Id
    corpus_manifest_hash: Hash
    retrieval_config_version: Id
    model_version: Id | None


class EvidenceMetadata(Closed):
    evidence_id: Id
    evidence_kind: Literal["passage", "cell"]
    source_version_id: Id
    issuer_id: Id
    source_type: SourceType
    publisher_or_form: str
    item_id: Id
    locator: str
    revision_label: str
    publication_or_acceptance_at: str | None
    verified_available_at: str | None
    observed_at: str | None
    ingested_at: str | None
    original_state: Literal["available", "withheld", "unavailable"]
    original_url: str | None = None


class CellProvenance(Closed):
    cell_id: Id
    source_digest: Hash
    exhibit_or_item: Id
    table: str
    row: str
    header_path: list[str]
    period_start: str
    period_end: str
    unit: str
    scale: DecimalString
    currency: str | None
    basis: str
    footnotes: list[str]
    original_text: str
    normalized_decimal: DecimalString
    extraction_version: Id


class Excerpt(Closed):
    display: Literal["excerpt"]
    metadata: EvidenceMetadata
    before: str
    excerpt: str
    after: str
    cell: CellProvenance | None = None


class MetadataOnly(Closed):
    display: Literal["metadata_only"]
    metadata: EvidenceMetadata


Evidence = Annotated[Excerpt | MetadataOnly, Field(discriminator="display")]


class Ranked(Closed):
    rank: Annotated[int, Field(ge=1)]
    evidence: Evidence


class Claim(Closed):
    claim_id: Id
    claim_type: Literal["issuer_disclosure", "publisher_report", "bounded_inference"]
    rendered_text: str
    speaker: str
    qualifiers: list[str]
    evidence_ids: list[Id] = Field(min_length=1, max_length=12)
    evidence_hash: Hash
    support_record_id: Id
    support_record_type: Literal["canonical_claim", "financial_cell"]
    rule_version: Id
    premise_claim_ids: list[Id] | None = None
    limits: str | None = None

    @model_validator(mode="after")
    def bounded(self):
        if self.claim_type == "bounded_inference" and (
            not self.premise_claim_ids or not self.limits
        ):
            raise ValueError("Bounded inference requires supported premises and limits")
        return self


class Operand(Closed):
    cell_id: Id
    amount: DecimalString
    unit: str
    scale: DecimalString
    currency: str | None
    period_start: str
    period_end: str
    basis: str
    table: str
    row: str
    header_path: list[str]
    footnotes: list[str]


class Calculation(Closed):
    claim_ids: list[Id] = Field(min_length=1)
    metric: str
    current: Operand
    prior: Operand
    absolute_change: DecimalString
    percent_change: DecimalString | None
    percentage_omitted_reason: Literal["ZERO_PRIOR"] | None
    formula: str
    rounding: Id


class Gap(Closed):
    kind: Literal[
        "missing_version_interval",
        "unverified_availability",
        "insufficient_evidence",
        "missing_unit_header",
        "incompatible_basis",
        "conflicting_footnote",
        "unsupported_table",
        "source_unavailable",
        "empty_scope",
    ]
    message: str
    related_source_ids: list[Id]
    interval_start_utc: str | None = None
    interval_end_utc: str | None = None


class Position(Closed):
    claim_id: Id
    evidence_ids: list[Id] = Field(min_length=1)
    source_at_utc: str


class Conflict(Closed):
    group_id: Id
    issuer_id: Id
    topic: str
    scope: str
    positions: list[Position] = Field(min_length=2)


class History(Closed):
    label: str
    source_version_id: Id
    replaced_by: Id | None
    evidence: Evidence


class SearchUnderstanding(Closed):
    original_question: str
    interpreted_question: str
    intent: str
    engine: str
    confidence: Literal["high", "medium", "low"]
    corrections: list[str]
    expansions: list[str]
    retrieval_stage: str
    strict_constraints: bool = False
    notice: str | None = None
    context_query_id: str | None = None
    candidate_strategy: str | None = None


class QueryBase(Closed):
    query_id: Id
    resolved_issuers: list[Issuer]
    cutoff: Cutoff
    coverage: Coverage
    provenance: Provenance
    understanding: SearchUnderstanding | None = None


class Material(QueryBase):
    claims: list[Claim]
    computations: list[Calculation]
    conflicts: list[Conflict]
    gaps: list[Gap]
    labeled_history: list[History]
    fallback_items: list[Evidence]
    search_results: list[Ranked] = Field(max_length=12)

    @model_validator(mode="after")
    def relationships(self):
        ids = {c.claim_id for c in self.claims}
        if len(ids) != len(self.claims):
            raise ValueError("Unique claims required")
        for claim in self.claims:
            if claim.premise_claim_ids and not set(claim.premise_claim_ids) <= ids:
                raise ValueError("Unbound inference premise")
        for conflict in self.conflicts:
            positions = [p.claim_id for p in conflict.positions]
            if len(set(positions)) != len(positions) or not set(positions) <= ids:
                raise ValueError("Unbound conflict position")
            by_id = {c.claim_id: c for c in self.claims}
            if any(
                set(p.evidence_ids) != set(by_id[p.claim_id].evidence_ids)
                for p in conflict.positions
            ):
                raise ValueError("Conflict evidence must match its validated claim")
        for calculation in self.computations:
            if not set(calculation.claim_ids) <= ids:
                raise ValueError("Calculation must bind material claim IDs")
        return self


class Answered(Material):
    status: Literal["answered"]

    @model_validator(mode="after")
    def supported(self):
        if not self.claims and not self.computations:
            raise ValueError("Answered requires a supported material result")
        if self.conflicts:
            raise ValueError(
                "An unresolved material conflict cannot be answered as settled"
            )
        return self


class Partial(Material):
    status: Literal["partial"]

    @model_validator(mode="after")
    def scoped(self):
        if not self.gaps or not (self.claims or self.computations):
            raise ValueError(
                "Partial requires supported results and an unresolved material gap"
            )
        return self


class Abstained(Material):
    status: Literal["abstained"]

    @model_validator(mode="after")
    def no_conclusion(self):
        if not self.gaps or self.claims or self.computations or self.conflicts:
            raise ValueError(
                "Abstention cannot contain an unsupported synthesized conclusion"
            )
        return self


class Clarify(Closed):
    query_id: Id
    status: Literal["clarify"]
    status_reason: Literal[
        "ISSUER_AMBIGUOUS",
        "ALIAS_INACTIVE",
        "ISSUER_NO_MATCH",
        "TIME_AMBIGUOUS",
        "CONTEXT_SCOPE_CHANGED",
        "QUERY_AMBIGUOUS",
    ]
    message: str
    clarification_candidates: list[dict]
    cutoff: Cutoff | None = None
    understanding: SearchUnderstanding | None = None


class SearchOnly(QueryBase):
    status: Literal["search_only"]
    status_reason: Literal[
        "SYNTHESIS_DISABLED",
        "INCIDENT_STOP",
        "DEADLINE_EXCEEDED",
        "BUDGET_EXHAUSTED",
        "VALIDATION_FALLBACK",
        "PROVIDER_UNAVAILABLE",
    ]
    search_results: list[Ranked] = Field(max_length=12)
    gaps: list[Gap]


QueryResponse = Annotated[
    Answered | Partial | Abstained | Clarify | SearchOnly, Field(discriminator="status")
]


class BriefAnswer(Closed):
    status: Literal["answered", "partial", "abstained"]
    resolved_issuers: list[Issuer]
    source_types: list[SourceType]
    claims: list[Claim]
    computations: list[Calculation]
    conflicts: list[Conflict]
    gaps: list[Gap]
    labeled_history: list[History]
    fallback_items: list[Evidence]
    search_results: list[Ranked]
    provenance: Provenance


class Confirmation(Closed):
    claim_id: Id
    evidence_hash: Hash
    actor_id: Id
    revision_id: Id
    verified_at: str


class HistoryEvent(Closed):
    event_id: Id
    revision_id: Id
    at: str
    actor_id: Id
    action: Literal[
        "draft_saved", "revised", "submitted", "accepted", "returned", "superseded"
    ]
    reason: str | None


class BriefView(Closed):
    brief_id: Id
    revision_id: Id
    revision: Annotated[int, Field(ge=1)]
    author_id: Id
    status: Literal["draft", "submitted", "accepted", "returned", "superseded"]
    cutoff: Cutoff
    question: str
    query_id: Id
    evidence_validity: Literal[
        "current", "corrected", "withdrawn", "revoked", "isolated"
    ]
    answer: BriefAnswer
    confirmations: list[Confirmation]
    notices: list[Notice]
    history: list[HistoryEvent]


class BriefList(Closed):
    items: list[BriefView]


class EvidenceRead(Closed):
    evidence: Evidence
    inspection_id: Id


class FieldError(Closed):
    field: str
    code: Literal[
        "REQUIRED",
        "MAX_LENGTH_EXCEEDED",
        "INVALID_FORMAT",
        "INVALID_VALUE",
        "UNKNOWN_FIELD",
        "NOT_PERMITTED",
        "OUT_OF_SCOPE",
    ]
    limit: int | None = None


class Error(Closed):
    error_code: str
    message: str
    field_errors: list[FieldError]
    trace_id: Id
    retry_after_seconds: int | None = None


class Candidate(Closed):
    issuer: Issuer
    alias: str
    effective_from: str
    effective_until: str | None


class IssuerResolution(Closed):
    state: Literal["exact", "suggested", "ambiguous", "inactive", "no_match"]
    candidates: list[Candidate]
    match_method: Literal["exact", "prefix", "fuzzy", "semantic"] = "exact"


class Suggestions(Closed):
    suggestions: list[str] = Field(max_length=5)
    engine: str


class ClaimOptions(Closed):
    items: list[Claim]


class SafeActor(Closed):
    id: Id
    role: Literal["analyst", "supervisor", "operator", "compliance", "owner"]
    active: bool
    scope: Id
    issuers: list[Id]


class Session(Closed):
    actor: SafeActor
    csrf_token: str


class Isolation(Closed):
    incident_id: Id
    surface: Literal["synthesis", "search", "evidence", "brief", "provider"]
    source_ids: list[Id]
    scope_unknown: bool
    changed_at: str


class ControlView(Closed):
    version: int
    state: Literal["enabled", "manual_pause", "incident_stop"]
    reason: (
        Literal["MANUAL_PAUSE", "CRITICAL_EXPOSURE", "CONTAINED_VALIDATION_FAILURE"]
        | None
    )
    incident_id: Id | None
    changed_at: str
    isolations: list[Isolation]


class Budget(Closed):
    period: Id
    tariff_version: Id
    mode: Literal["fixture"]
    reserved_usd: DecimalString
    settled_usd: DecimalString
    monthly_cap_usd: DecimalString
    request_cap_usd: DecimalString


class Checkpoint(Closed):
    source_id: Id
    at: str | None


class Job(Closed):
    job_id: Id
    job_version: int
    source_id: Id
    status: Literal[
        "queued", "in_progress", "transient_wait", "completed", "quarantined"
    ]
    next_eligible_at: str | None
    retry_eligible: bool
    reason: Notice | None


class SendReceipt(Closed):
    send_id: Id
    source_id: Id
    job_id: Id
    at: str
    actual_send_utc: str | None = None
    request_identity: str
    mode: Literal["replay", "http-replay"]


class Attempt(Closed):
    attempt_id: Id
    query_id: Id
    attempt: int
    status: str
    reserved_usd: DecimalString
    actual_usd: DecimalString
    input_tokens: int
    visible_output_tokens: int
    reasoning_tokens: int
    tariff_version: Id
    period: Id
    mode: Literal["fixture"]
    evidence_ids: list[Id]
    payload_fields: list[str]
    at: str
    elapsed_seconds: str | None = None


class OpsView(Closed):
    coverage: Coverage
    checkpoints: list[Checkpoint]
    queue_depth: int
    jobs: list[Job]
    budget: Budget
    control: ControlView
    send_receipts: list[SendReceipt]
    attempts: list[Attempt]


class AuditEvent(Closed):
    event_id: Id
    at: str
    actor_id: Id
    action: Id
    scope: Id
    outcome: Id
    trace_id: Id
    config_versions: dict[str, str]


class AuditList(Closed):
    events: list[AuditEvent]


class Measure(Closed):
    metric_id: Id
    value: DecimalString | None
    unit: str
    numerator: int | None
    denominator: int | None
    verdict: Literal["met", "missed", "unverified", "out_of_scope"]
    reason: Notice | None


class Report(Closed):
    report_id: Id
    gate_id: Literal[
        "AC-023",
        "AC-024",
        "AC-033",
        "AC-035",
        "EV-01",
        "EV-02",
        "EV-03",
        "EV-04",
        "EV-05",
        "EV-06",
        "EV-07",
    ]
    scope: Literal["portfolio", "firm_entry", "pilot_exit", "broader_use", "adoption"]
    mode: Literal["fixture", "observed"]
    manifest_hash: Hash | None
    report_state: Literal["unmeasured", "available", "incomplete"]
    gate_verdict: Literal["met", "missed", "unverified", "out_of_scope"]
    measures: list[Measure]
    evidence_refs: list[str]


class ReportList(Closed):
    reports: list[Report]


class PolicySummary(Closed):
    policy_version: Id
    rights_state: Literal["active", "restricted", "revoked", "unverified"]
    retention_state: Literal["approved", "pending", "unverified"]
    holds: list[Notice]


class RecoverySummary(Closed):
    state: Literal["maintenance", "replaying_controls", "verifying", "ready", "failed"]
    checkpoint_at: str | None
    proof_refs: list[Id]
    notice: Notice
    elapsed_seconds: str | None = None
    loss_window_seconds: str | None = None
    replayed_events: int | None = None


class RetryResult(Closed):
    job_id: Id
    status: Literal[
        "queued", "in_progress", "transient_wait", "completed", "quarantined"
    ]
    job_version: int


class Fence(Closed):
    fence: str


class SignedOut(Closed):
    signed_out: bool
