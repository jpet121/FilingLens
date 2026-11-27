"""Short change questions must expose current eligible evidence without guessing a change."""

import pytest
from conftest import sign_in
from test_claims import ask


@pytest.mark.parametrize("question", ["What changed?", "What has changed?"])
def test_broad_change_request_shows_evidence_and_an_explicit_comparison_gap(
    desk, question
):
    client, credentials = desk
    sign_in(client, credentials)
    response = ask(client, question=question)
    assert response.status_code == 200, response.text
    result = response.json()
    assert sorted(
        item["evidence"]["metadata"]["evidence_id"] for item in result["search_results"]
    ) == ["F1", "N1"]
    assert result["status"] == "partial"
    assert result["conflicts"] and result["claims"]
    assert any("comparison" in gap["message"].casefold() for gap in result["gaps"])
    assert result["computations"] == []
    assert any(
        claim["rendered_text"]
        == "Management reaffirmed full-year revenue guidance, assuming timely renewal of the supply contract."
        for claim in result["claims"]
    )
    page = client.post(
        "/ui/queries",
        headers={"Idempotency-Key": "browser-short-change"},
        json={
            "question": question,
            "issuer_ids": ["alder"],
            "as_of_utc": "2026-06-01T09:40:00Z",
            "display_timezone": "America/Chicago",
            "source_types": ["8-K", "news"],
        },
    )
    assert page.status_code == 200
    assert "No eligible matching evidence." not in page.text
    assert "Inspect F1" in page.text


def test_specific_unsupported_topic_does_not_turn_into_guidance_overview(desk):
    client, credentials = desk
    sign_in(client, credentials)
    result = ask(client, question="What changed in dividend policy?").json()
    assert result["status"] == "abstained"
    assert result["claims"] == [] and result["computations"] == []


@pytest.mark.parametrize(
    "cutoff,ids,status",
    [("08:59", [], "abstained"), ("10:00", ["F1", "N2"], "partial")],
)
def test_change_overview_keeps_cutoff_and_correction_eligibility(
    desk, cutoff, ids, status
):
    client, credentials = desk
    sign_in(client, credentials)
    result = ask(client, cutoff=cutoff, question="What changed?").json()
    assert result["status"] == status
    assert (
        sorted(
            item["evidence"]["metadata"]["evidence_id"]
            for item in result["search_results"]
        )
        == ids
    )
    assert all("N1" not in claim["evidence_ids"] for claim in result.get("claims", []))


def test_change_overview_preserves_search_when_operator_disables_synthesis(desk):
    client, credentials = desk
    sign_in(client, credentials, "operator")
    response = client.put(
        "/api/v1/ops/synthesis-control",
        headers={"Idempotency-Key": "pause-overview"},
        json={"expected_version": 0, "reason": "Short-question fallback test"},
    )
    assert response.status_code == 200
    sign_in(client, credentials)
    result = ask(client, question="What changed?").json()
    assert result["status"] == "search_only"
    assert result["status_reason"] == "SYNTHESIS_DISABLED"
    assert sorted(
        item["evidence"]["metadata"]["evidence_id"] for item in result["search_results"]
    ) == ["F1", "N1"]
    assert "claims" not in result


def test_warm_change_overview_omits_text_when_excerpt_rights_are_removed(
    desk, tmp_path
):
    import json
    from test_ingestion import cli
    from test_administration import authorized_file

    client, credentials = desk
    sign_in(client, credentials)
    query = ask(client, question="What changed?", sources=["8-K"]).json()
    assert query["claims"]
    path = tmp_path / "rights.json"
    path.write_text(json.dumps({"source_id": "edgar", "changes": {"excerpt": False}}))
    cli(
        "policy",
        "--file",
        str(path),
        *authorized_file(tmp_path, credentials, "compliance")
    )
    reopened = client.get("/api/v1/queries/" + query["query_id"])
    assert reopened.status_code == 200
    body = reopened.json()
    assert body["status"] == "abstained" and body["claims"] == []
    assert body["search_results"][0]["evidence"]["display"] == "metadata_only"
    assert (
        "We reaffirm" not in reopened.text
        and "assuming timely renewal" not in reopened.text
    )
    assert ask(client, question="What changed?", sources=["8-K"]).status_code == 403
