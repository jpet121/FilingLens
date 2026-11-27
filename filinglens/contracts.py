from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic import model_validator
from decimal import Decimal

SourceType = Literal["10-K", "10-Q", "8-K", "10-K/A", "10-Q/A", "8-K/A", "news"]


def instant(value: str) -> datetime:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z", value):
        raise ValueError(
            "UTC RFC 3339 instant with supported microsecond precision required"
        )
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class Closed(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class QueryRequest(Closed):
    question: str = Field(min_length=1, max_length=2000)
    issuer_ids: list[str] = Field(min_length=1, max_length=20)
    as_of_utc: str
    display_timezone: str
    source_types: list[SourceType] = Field(min_length=1, max_length=7)
    context_query_id: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")

    @field_validator("question")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("Question required")
        return value

    @field_validator("as_of_utc")
    @classmethod
    def valid_time(cls, value):
        instant(value)
        return value

    @field_validator("display_timezone")
    @classmethod
    def valid_zone(cls, value):
        try:
            ZoneInfo(value)
        except (ValueError, ZoneInfoNotFoundError):
            raise ValueError("Supported IANA zone required") from None
        return value

    @field_validator("issuer_ids", "source_types")
    @classmethod
    def unique(cls, values):
        if len(values) != len(set(values)):
            raise ValueError("Unique values required")
        return values


class SourceRecord(Closed):
    evidence_id: str = Field(min_length=1, max_length=128)
    source_id: str
    issuer_id: str
    source_type: SourceType
    item_id: str
    locator: str
    publisher_or_form: str
    publication_or_acceptance_at: str
    verified_available_at: str | None
    observed_at: str
    content: str | None
    mode: Literal["recorded", "synthetic"]
    proof_kind: Literal["authenticated_metadata", "immutable_capture", "unverified"]
    revision_label: str = "Original"
    section: str = "body"
    logical_id: str
    replaces: str | None = None
    original_url: str | None = None
    curator_claim: dict | None = None
    claim_period: str | None = None

    @field_validator(
        "publication_or_acceptance_at", "verified_available_at", "observed_at"
    )
    @classmethod
    def source_time(cls, value):
        if value is not None:
            instant(value)
        return value


class UniverseIssuer(Closed):
    issuer_id: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,63}$")
    cik: str = Field(pattern=r"^\d{10}$")
    legal_name: str = Field(min_length=1, max_length=128)


class UniverseAlias(Closed):
    issuer_id: str
    alias: str = Field(min_length=1, max_length=128)
    effective_from: str
    effective_until: str | None

    @model_validator(mode="after")
    def interval(self):
        start = instant(self.effective_from)
        if self.effective_until is not None and instant(self.effective_until) <= start:
            raise ValueError("Alias interval must be increasing")
        return self


class UniverseConfiguration(Closed):
    issuers: list[UniverseIssuer] = Field(min_length=1, max_length=20)
    aliases: list[UniverseAlias] = Field(max_length=200)
    grants: dict[str, list[str]]


class SaveBrief(Closed):
    query_id: str


class Expected(Closed):
    expected_revision_id: str
    expected_revision: int = Field(ge=1)
    expected_state: Literal["draft", "submitted", "accepted", "returned", "superseded"]


class Review(Expected):
    decision: Literal["accepted", "returned"]
    reason: str | None = Field(default=None, max_length=2000)


class Inspection(Closed):
    evidence_id: str
    evidence_hash: str


class Confirmation(Closed):
    evidence_hash: str
    inspection_ids: list[str] = Field(min_length=1, max_length=12)


class RevisionRequest(Expected):
    query_id: str | None = None


class Correction(Expected):
    claim_id: str
    replacement_support_record_id: str


class Pause(Closed):
    expected_version: int = Field(ge=0)
    reason: str = Field(min_length=1, max_length=500)


class RestorationEvidence(Closed):
    reproducer_ref: str
    adjacent_boundary_refs: list[str] = Field(min_length=1)
    critical_regression_refs: list[str] = Field(min_length=1)
    rights_check_refs: list[str] = Field(min_length=1)
    restored_behavior_ref: str


class Restore(Closed):
    expected_version: int = Field(ge=0)
    incident_id: str
    evidence: RestorationEvidence


class IncidentRestore(Closed):
    expected_version: int = Field(ge=0)
    evidence: RestorationEvidence


class Retry(Closed):
    job_id: str
    expected_job_version: int = Field(ge=1)


class ReplayAttempt(Closed):
    status: Literal["ok", "transient", "invalid", "unavailable"] = "ok"
    reserve_usd: str = Field(default="0.00", pattern=r"^\d+(?:\.\d+)?$", max_length=64)
    actual_usd: str = Field(default="0.00", pattern=r"^\d+(?:\.\d+)?$", max_length=64)
    delay_seconds: int | float = Field(default=0, ge=0, le=60, allow_inf_nan=False)
    input_tokens: int | None = None
    visible_output_tokens: int = Field(default=0, ge=0)
    reasoning_tokens: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def cost_bound(self):
        if Decimal(self.actual_usd) > Decimal(self.reserve_usd):
            raise ValueError("Actual replay cost cannot exceed its reserved maximum")
        return self


class ReplayConfiguration(Closed):
    candidate_overrides: dict[str, object] = Field(default_factory=dict)
    control_clock: str | None = None
    coverage_clock: str | None = None
    attempts: list[ReplayAttempt] = Field(default_factory=lambda: [ReplayAttempt()])
    carried_fixture_spend_usd: str | None = Field(
        default=None, pattern=r"^\d+(?:\.\d+)?$", max_length=64
    )

    @field_validator("control_clock", "coverage_clock")
    @classmethod
    def clock(cls, value):
        if value is not None:
            instant(value)
        return value
