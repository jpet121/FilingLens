from conftest import sign_in
import pytest
import json
from test_ingestion import cli


def ask(
    client,
    cutoff="09:40",
    question="What is the full-year revenue guidance?",
    key="ask",
    sources=None,
):
    return client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": key},
        json={
            "question": question,
            "issuer_ids": ["alder"],
            "as_of_utc": f"2026-06-01T{cutoff}:00Z",
            "display_timezone": "UTC",
            "source_types": sources or ["8-K", "news"],
        },
    )


def test_supported_filing_renders_qualified_claim_instead_of_abstaining(desk):
    client, credentials = desk
    sign_in(client, credentials)
    response = ask(client, sources=["8-K"])
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "answered"
    assert result["claims"][0]["claim_type"] == "issuer_disclosure"
    assert (
        result["claims"][0]["rendered_text"]
        == "Management reaffirmed full-year revenue guidance, assuming timely renewal of the supply contract."
    )
    assert result["claims"][0]["evidence_ids"] == ["F1"]


@pytest.mark.parametrize(
    "cutoff,status,conflicts,history",
    [
        ("08:59", "abstained", 0, []),
        ("09:30", "partial", 0, []),
        ("09:40", "partial", 1, []),
        ("10:00", "answered", 0, ["N1"]),
    ],
)
def test_worked_case_keeps_conflict_and_history_distinct(
    desk, cutoff, status, conflicts, history
):
    client, credentials = desk
    sign_in(client, credentials)
    result = ask(client, cutoff=cutoff).json()
    assert result["status"] == status
    assert len(result["conflicts"]) == conflicts
    assert [h["source_version_id"] for h in result["labeled_history"]] == history
    if conflicts:
        assert len({p["claim_id"] for p in result["conflicts"][0]["positions"]}) == 2


@pytest.mark.parametrize(
    "override",
    [
        {"direction": "raised"},
        {"qualifiers": []},
        {"speaker": "Harbor Ledger"},
        {"relation": "renewal caused reaffirmation"},
    ],
)
def test_unsupported_provider_variants_never_render_on_live_or_reopen(
    desk, tmp_path, override
):
    client, credentials = desk
    sign_in(client, credentials)
    path = tmp_path / "provider.json"
    path.write_text(json.dumps({"candidate_overrides": {"F1": override}}))
    cli("replay", "--file", str(path))
    response = ask(client, sources=["8-K"])
    result = response.json()
    assert result["status"] == "search_only"
    assert "claims" not in result
    assert (
        result["search_results"][0]["evidence"]["excerpt"]
        == "We reaffirm full-year revenue guidance, assuming timely renewal of the supply contract."
    )
    reopened = client.get("/api/v1/queries/" + result["query_id"]).json()
    assert reopened["status"] == "search_only" and "claims" not in reopened


@pytest.mark.parametrize(
    "question",
    [
        "My customer Jane Doe has account 12345678. What guidance?",
        "My client lives at 42 Example Street. What guidance?",
        "Contact jane@example.com about guidance.",
    ],
)
def test_sensitive_question_is_rejected_without_echoing_it(desk, question):
    client, credentials = desk
    sign_in(client, credentials)
    response = ask(client, question=question)
    assert response.status_code == 422
    assert response.json()["error_code"] == "SENSITIVE_INPUT_REJECTED"
    assert question not in response.text


def test_source_timeline_reports_publication_and_availability_without_inventing_event_times(
    desk,
):
    client, credentials = desk
    sign_in(client, credentials)
    result = ask(
        client,
        cutoff="10:00",
        question="Show the source event timeline for this issuer.",
    ).json()
    assert result["status"] == "partial"
    assert result["claims"]
    assert any(
        "2026-06-01T09:40:00Z" in c["rendered_text"] and "F1" in c["evidence_ids"]
        for c in result["claims"]
    )
    assert any("underlying event" in g["message"] for g in result["gaps"])
