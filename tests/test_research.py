from fastapi.testclient import TestClient
from filinglens.app import create_app
from conftest import sign_in
import pytest


def test_anonymous_research_exposes_no_source_content():
    with TestClient(create_app()) as client:
        response = client.post("/api/v1/queries", json={})
        assert response.status_code == 401
        assert response.json()["error_code"] == "AUTHENTICATION_REQUIRED"


def test_seeded_analyst_can_sign_in_without_selecting_a_role(desk):
    client, credentials = desk
    session = sign_in(client, credentials)
    assert session["actor"]["role"] == "analyst"
    assert client.get("/api/v1/session").json()["actor"]["id"] == "analyst"


def test_analyst_searches_recorded_filing_and_opens_exact_evidence(desk):
    client, credentials = desk
    sign_in(client, credentials)
    response = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "filing-search"},
        json={
            "question": "What is the full-year guidance?",
            "issuer_ids": ["alder"],
            "as_of_utc": "2026-06-01T09:40:00Z",
            "display_timezone": "America/Chicago",
            "source_types": ["8-K"],
        },
    )
    assert response.status_code == 200, response.text
    assert [
        r["evidence"]["metadata"]["evidence_id"]
        for r in response.json()["search_results"]
    ] == ["F1"]
    passage = client.get("/api/v1/passages/F1").json()
    assert (
        passage["excerpt"]
        == "We reaffirm full-year revenue guidance, assuming timely renewal of the supply contract."
    )
    assert passage["metadata"]["locator"] == "Outlook / paragraph 1"


def test_research_form_has_labeled_scope_controls(desk):
    client, credentials = desk
    sign_in(client, credentials)
    page = client.get("/ui/research")
    assert page.status_code == 200
    assert 'name="question"' in page.text
    assert "UTC cutoff" in page.text
    assert "<dialog" in page.text


@pytest.mark.parametrize(
    "cutoff,expected",
    [
        ("08:59", []),
        ("09:30", ["N1"]),
        ("09:40", ["F1", "N1"]),
        ("10:00", ["F1", "N2"]),
    ],
)
def test_worked_case_selects_versions_by_verified_public_time(desk, cutoff, expected):
    client, credentials = desk
    sign_in(client, credentials)
    result = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": cutoff},
        json={
            "question": "full year revenue guidance",
            "issuer_ids": ["alder"],
            "as_of_utc": f"2026-06-01T{cutoff}:00Z",
            "display_timezone": "UTC",
            "source_types": ["8-K", "news"],
        },
    ).json()
    assert (
        sorted(
            r["evidence"]["metadata"]["evidence_id"] for r in result["search_results"]
        )
        == expected
    )
