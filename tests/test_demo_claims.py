"""Source-bound extraction used by the richer role-scoped demo corpus."""

import json
from pathlib import Path
import pytest
from conftest import sign_in
from test_ingestion import cli


def test_alpine_news_guidance_is_verified_against_the_selected_issuer(desk, tmp_path):
    client, credentials = desk
    source = dict(
        json.loads(Path("fixtures/N1.json").read_text()),
        evidence_id="ALPINE-NEWS",
        logical_id="ALPINE-NEWS",
        issuer_id="alpine",
        content="Alpine Systems reaffirmed its full-year revenue guidance, assuming timely renewal of the supply contract.",
    )
    path = tmp_path / "alpine.json"
    path.write_text(json.dumps(source))
    cli("ingest", "--file", str(path))
    sign_in(client, credentials)
    response = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "alpine-news"},
        json={
            "question": "What is 2026 full-year revenue guidance?",
            "issuer_ids": ["alpine"],
            "as_of_utc": "2026-06-01T10:00:00Z",
            "display_timezone": "UTC",
            "source_types": ["news"],
        },
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "partial" and len(result["claims"]) == 1
    assert result["claims"][0]["claim_type"] == "publisher_report"
    assert result["claims"][0]["evidence_ids"] == ["ALPINE-NEWS"]
    assert result["claims"][0]["qualifiers"] == [
        "assuming timely renewal of the supply contract"
    ]


def test_guidance_comparison_is_not_replaced_by_a_revenue_table(desk):
    client, credentials = desk
    cli("ingest", "--file", "fixtures/Q2.json")
    sign_in(client, credentials)
    response = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "compare-sources"},
        json={
            "question": "Compare the filing and news on 2026 full-year revenue guidance",
            "issuer_ids": ["alder"],
            "as_of_utc": "2026-06-01T10:00:00Z",
            "display_timezone": "UTC",
            "source_types": ["8-K", "10-Q", "news"],
        },
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "answered"
    assert result["computations"] == []
    assert {claim["claim_type"] for claim in result["claims"]} == {
        "issuer_disclosure",
        "publisher_report",
    }


@pytest.mark.parametrize(
    "question,period",
    [
        ("Compare Q2 revenue year-over-year", "2026-06-30"),
        ("Compare 2025 Q2 revenue year-over-year", "2025-06-30"),
    ],
)
def test_financial_query_uses_latest_or_explicitly_requested_period(
    desk, tmp_path, question, period
):
    client, credentials = desk
    base = json.loads(Path("fixtures/Q2.json").read_text())
    for year, identity in [(2025, "A-OLDER-Q2"), (2026, "Z-LATEST-Q2")]:
        raw = (
            base["content"]
            .replace("2025", "PRIOR")
            .replace("2026", str(year))
            .replace("PRIOR", str(year - 1))
        )
        source = dict(
            base,
            evidence_id=identity,
            logical_id=identity,
            content=raw,
            publication_or_acceptance_at=f"{year}-07-31T12:00:00Z",
            verified_available_at=f"{year}-07-31T12:00:00Z",
            observed_at=f"{year}-07-31T12:00:00Z",
        )
        path = tmp_path / (identity + ".json")
        path.write_text(json.dumps(source))
        cli("ingest", "--file", str(path))
    sign_in(client, credentials)
    response = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "latest-quarter"},
        json={
            "question": question,
            "issuer_ids": ["alder"],
            "as_of_utc": "2026-11-20T18:00:00Z",
            "display_timezone": "UTC",
            "source_types": ["10-Q"],
        },
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "answered"
    assert result["computations"][0]["current"]["period_end"] == period


def test_news_naming_another_issuer_cannot_support_the_selected_issuer(desk, tmp_path):
    client, credentials = desk
    source = dict(
        json.loads(Path("fixtures/N1.json").read_text()),
        evidence_id="WRONG-ISSUER-NEWS",
        logical_id="WRONG-ISSUER-NEWS",
        issuer_id="alpine",
        content="Alder Systems reaffirmed its full-year revenue guidance, assuming timely renewal of the supply contract.",
    )
    path = tmp_path / "wrong-issuer.json"
    path.write_text(json.dumps(source))
    cli("ingest", "--file", str(path))
    sign_in(client, credentials)
    response = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "wrong-issuer-news"},
        json={
            "question": "What is 2026 full-year revenue guidance?",
            "issuer_ids": ["alpine"],
            "as_of_utc": "2026-06-01T10:00:00Z",
            "display_timezone": "UTC",
            "source_types": ["news"],
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "abstained"
    assert response.json()["claims"] == []
