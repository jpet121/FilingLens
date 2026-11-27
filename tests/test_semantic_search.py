"""Natural language interpretation at the approved public HTTP boundary."""

from conftest import sign_in
import pytest
import json
from pathlib import Path
from test_ingestion import cli


def test_conversational_guidance_paraphrase_returns_the_supported_qualified_answer(
    desk,
):
    client, credentials = desk
    sign_in(client, credentials)
    response = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "semantic-guidance"},
        json={
            "question": "where are sales expected to land this year?",
            "issuer_ids": ["alder"],
            "as_of_utc": "2026-06-01T09:40:00Z",
            "display_timezone": "UTC",
            "source_types": ["8-K"],
        },
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "answered"
    assert (
        result["claims"][0]["rendered_text"]
        == "Management reaffirmed full-year revenue guidance, assuming timely renewal of the supply contract."
    )
    assert result["claims"][0]["evidence_ids"] == ["F1"]
    assert result["understanding"]["intent"] == "guidance"
    assert (
        result["understanding"]["original_question"]
        == "where are sales expected to land this year?"
    )


@pytest.mark.parametrize(
    "question,missing",
    [
        ("What is full-year revenue guidance and EBITDA?", "EBITDA"),
        ("What is full-year revenue guidance for 2025 and 2026?", "2025"),
    ],
)
def test_interpretation_does_not_drop_unsupported_metrics_or_requested_years(
    desk, question, missing
):
    client, credentials = desk
    sign_in(client, credentials)
    response = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "preserve-constraints"},
        json={
            "question": question,
            "issuer_ids": ["alder"],
            "as_of_utc": "2026-06-01T09:40:00Z",
            "display_timezone": "UTC",
            "source_types": ["8-K"],
        },
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "partial"
    assert any(missing in gap["message"] for gap in result["gaps"])


def test_semantic_retrieval_finds_paraphrased_evidence_without_inventing_a_claim(
    desk, tmp_path
):
    client, credentials = desk
    source = dict(
        json.loads(Path("fixtures/F1.json").read_text()),
        evidence_id="CYBER",
        logical_id="CYBER",
        content="Intruders encrypted factory computers. Production stopped for three days during recovery of the affected systems.",
    )
    path = tmp_path / "cyber.json"
    path.write_text(json.dumps(source))
    cli("ingest", "--file", str(path))
    sign_in(client, credentials)
    body = dict(
        question="ransomware disrupted manufacturing?",
        issuer_ids=["alder"],
        as_of_utc="2026-06-01T09:40:00Z",
        display_timezone="UTC",
        source_types=["8-K"],
    )
    result = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "cyber"}, json=body
    ).json()
    assert result["search_results"][0]["evidence"]["metadata"]["evidence_id"] == "CYBER"
    assert result["status"] == "abstained" and not result["claims"]
    assert result["understanding"]["retrieval_stage"] == "hybrid_semantic"
    strict = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "strict-cyber"},
        json=dict(body, question='"xzqv992_unindexed_string" ransomware'),
    ).json()
    assert strict["search_results"] == [] and strict["status"] == "abstained"


def test_typo_guidance_and_dated_fuzzy_issuer_lookup_are_disclosed(desk):
    client, credentials = desk
    sign_in(client, credentials)
    body = dict(
        question="revnue guidnce?",
        issuer_ids=["alder"],
        as_of_utc="2026-06-01T09:40:00Z",
        display_timezone="UTC",
        source_types=["8-K"],
    )
    result = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "typo"}, json=body
    ).json()
    assert result["status"] == "answered"
    assert result["understanding"]["corrections"] == [
        "revnue → revenue",
        "guidnce → guidance",
    ]
    match = client.get(
        "/api/v1/issuers/resolve",
        params={"alias": "Aldar Systms", "as_of_utc": body["as_of_utc"]},
    ).json()
    assert match["state"] == "suggested"
    assert match["candidates"][0]["issuer"]["issuer_id"] == "alder"
    assert match["match_method"] == "fuzzy"


def test_predictions_are_scoped_to_current_eligible_sources_and_research_roles(desk):
    client, credentials = desk
    sign_in(client, credentials)
    body = dict(
        question="where are sal",
        issuer_ids=["alder"],
        as_of_utc="2026-06-01T09:40:00Z",
        display_timezone="UTC",
        source_types=["8-K"],
    )
    response = client.post("/api/v1/search/suggestions", json=body)
    assert response.status_code == 200, response.text
    assert any("guidance" in text.lower() for text in response.json()["suggestions"])
    empty = client.post(
        "/api/v1/search/suggestions", json=dict(body, as_of_utc="2020-01-01T00:00:00Z")
    ).json()
    assert empty["suggestions"] == []
    sign_in(client, credentials, "outsider")
    assert client.post("/api/v1/search/suggestions", json=body).status_code == 403
    assert (
        client.get(
            "/api/v1/issuers/resolve",
            params={"alias": "Aldar", "as_of_utc": body["as_of_utc"]},
        ).json()["candidates"]
        == []
    )
    sign_in(client, credentials, "operator")
    assert client.post("/api/v1/search/suggestions", json=body).status_code == 403


def test_followup_uses_only_explicit_same_author_compatible_context(desk):
    client, credentials = desk
    cli("ingest", "--file", "fixtures/Q2.json")
    sign_in(client, credentials)
    body = dict(
        question="Compare Q2 revenue year over year",
        issuer_ids=["alder"],
        as_of_utc="2026-07-01T12:00:00Z",
        display_timezone="UTC",
        source_types=["10-Q"],
    )
    first = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "first"}, json=body
    ).json()
    follow = dict(
        body, question="how much did it go up?", context_query_id=first["query_id"]
    )
    response = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "follow"}, json=follow
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "answered"
    assert result["computations"][0]["percent_change"] == "20.00"
    assert result["understanding"]["context_query_id"] == first["query_id"]
    changed = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "changed"},
        json=dict(follow, issuer_ids=["alpine"]),
    ).json()
    assert (
        changed["status"] == "clarify"
        and changed["status_reason"] == "CONTEXT_SCOPE_CHANGED"
    )
    sign_in(client, credentials, "analyst2")
    assert (
        client.post(
            "/api/v1/queries", headers={"Idempotency-Key": "other"}, json=follow
        ).status_code
        == 403
    )


def test_embedding_rights_and_post_backup_revocation_apply_to_semantic_retrieval(
    desk, tmp_path
):
    from test_administration import authorized_file

    client, credentials = desk
    source = dict(
        json.loads(Path("fixtures/F1.json").read_text()),
        evidence_id="CYBER",
        logical_id="CYBER",
        content="Intruders encrypted factory computers. Production stopped for three days during recovery of the affected systems.",
    )
    path = tmp_path / "cyber.json"
    path.write_text(json.dumps(source))
    cli("ingest", "--file", str(path))
    receipt = cli("index-search", *authorized_file(tmp_path, credentials, "operator"))
    assert receipt["indexed_source_versions"] == 4
    sign_in(client, credentials)
    body = dict(
        question="ransomware disrupted manufacturing?",
        issuer_ids=["alder"],
        as_of_utc="2026-06-01T09:40:00Z",
        display_timezone="UTC",
        source_types=["8-K"],
    )
    result = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "before"}, json=body
    ).json()
    assert result["search_results"][0]["evidence"]["metadata"]["evidence_id"] == "CYBER"
    backup = tmp_path / "semantic-backup.enc"
    cli(
        "backup",
        "--file",
        str(backup),
        *authorized_file(tmp_path, credentials, "operator")
    )
    change = tmp_path / "policy.json"
    change.write_text(json.dumps({"source_id": "edgar", "changes": {"embed": False}}))
    cli(
        "policy",
        "--file",
        str(change),
        *authorized_file(tmp_path, credentials, "compliance")
    )
    result = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "after"}, json=body
    ).json()
    assert result["search_results"] == []
    cli(
        "restore",
        "--file",
        str(backup),
        *authorized_file(tmp_path, credentials, "operator")
    )
    sign_in(client, credentials)
    result = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "restored"}, json=body
    ).json()
    assert result["search_results"] == []


@pytest.mark.parametrize(
    "question",
    [
        '"xzqv992_unindexed_string" guidance',
        "guidance -renewal",
        "guidance site:unmatched.example",
        "guidance filetype:unindexed",
        "guidance unknown:operator",
    ],
)
def test_strict_operators_never_relax_to_semantic_results(desk, question):
    client, credentials = desk
    sign_in(client, credentials)
    response = client.post(
        "/ui/queries",
        headers={"Idempotency-Key": "strict"},
        json=dict(
            question=question,
            issuer_ids=["alder"],
            as_of_utc="2026-06-01T09:40:00Z",
            display_timezone="UTC",
            source_types=["8-K"],
        ),
    )
    assert response.status_code == 200, response.text
    assert "did not match eligible documents" in response.text
    assert 'class="claim"' not in response.text


def test_financial_paraphrase_retains_the_period_and_unsupported_metric_guard(desk):
    client, credentials = desk
    cli("ingest", "--file", "fixtures/Q2.json")
    sign_in(client, credentials)
    body = dict(
        question="Second quarter sales versus the same quarter last year",
        issuer_ids=["alder"],
        as_of_utc="2026-07-01T12:00:00Z",
        display_timezone="UTC",
        source_types=["10-Q"],
    )
    result = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "sales"}, json=body
    ).json()
    assert result["status"] == "answered"
    assert result["computations"][0]["percent_change"] == "20.00"
    unsupported = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "profit"},
        json=dict(
            body, question="Second quarter profit versus the same quarter last year"
        ),
    ).json()
    assert unsupported["status"] == "abstained"
    assert unsupported["claims"] == [] and unsupported["computations"] == []


def test_context_keeps_previous_strict_constraints_and_cannot_cross_login_sessions(
    desk,
):
    client, credentials = desk
    sign_in(client, credentials)
    body = dict(
        question='"xzqv992_unindexed_string" guidance',
        issuer_ids=["alder"],
        as_of_utc="2026-06-01T09:40:00Z",
        display_timezone="UTC",
        source_types=["8-K"],
    )
    first = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "strict-first"}, json=body
    ).json()
    follow = dict(body, question="what about that?", context_query_id=first["query_id"])
    result = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "strict-follow"}, json=follow
    ).json()
    assert result["search_results"] == [] and result["status"] == "abstained"
    client.delete("/api/v1/session")
    sign_in(client, credentials)
    assert (
        client.post(
            "/api/v1/queries", headers={"Idempotency-Key": "new-session"}, json=follow
        ).status_code
        == 403
    )


@pytest.mark.parametrize(
    "question",
    [
        "guidance unknown:",
        "guidance site: unmatched.example",
        "guidance filetype:",
        'guidance ""',
        'guidance " "',
    ],
)
def test_malformed_operators_fail_closed(desk, question):
    client, credentials = desk
    sign_in(client, credentials)
    response = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "malformed"},
        json=dict(
            question=question,
            issuer_ids=["alder"],
            as_of_utc="2026-06-01T09:40:00Z",
            display_timezone="UTC",
            source_types=["8-K"],
        ),
    )
    assert response.status_code == 200, response.text
    assert response.json()["search_results"] == []


def test_relative_followup_never_rewrites_quoted_years_or_operator_values(
    desk, tmp_path
):
    client, credentials = desk
    source = dict(
        json.loads(Path("fixtures/F1.json").read_text()),
        evidence_id="URL",
        logical_id="URL",
        original_url="https://www.sec.gov/Archives/fictional-source.pdf",
    )
    path = tmp_path / "url.json"
    path.write_text(json.dumps(source))
    cli("ingest", "--file", str(path))
    sign_in(client, credentials)
    body = dict(
        question="guidance site:sec.gov",
        issuer_ids=["alder"],
        as_of_utc="2026-06-01T09:40:00Z",
        display_timezone="UTC",
        source_types=["8-K"],
    )
    first = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "url-first"}, json=body
    ).json()
    assert [
        x["evidence"]["metadata"]["evidence_id"] for x in first["search_results"]
    ] == ["URL"]
    follow = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "url-follow"},
        json=dict(
            body, question="what about that?", context_query_id=first["query_id"]
        ),
    ).json()
    assert [
        x["evidence"]["metadata"]["evidence_id"] for x in follow["search_results"]
    ] == ["URL"]
    quoted = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "quoted-first"},
        json=dict(body, question='"2026" guidance'),
    ).json()
    assert quoted["search_results"] == []
    relative = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "quoted-follow"},
        json=dict(
            body, question="what about last year?", context_query_id=quoted["query_id"]
        ),
    ).json()
    assert relative["search_results"] == []
    assert '"2026"' in relative["understanding"]["interpreted_question"]


def test_retention_redacts_interpretations_in_empty_followup_descendants(
    desk, tmp_path
):
    from test_administration import authorized_file

    client, credentials = desk
    sign_in(client, credentials)
    body = dict(
        question="What is full-year revenue guidance?",
        issuer_ids=["alder"],
        as_of_utc="2026-06-01T09:40:00Z",
        display_timezone="UTC",
        source_types=["8-K"],
    )
    first = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "retention-first"}, json=body
    ).json()
    follow = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "retention-follow"},
        json=dict(
            body,
            question='what about that "xzqv992_unindexed_string"?',
            context_query_id=first["query_id"],
        ),
    ).json()
    assert follow["search_results"] == []
    assert follow["understanding"]["context_query_id"] == first["query_id"]
    change = tmp_path / "policy.json"
    change.write_text(
        json.dumps({"source_id": "edgar", "changes": {"retain": False, "hold": False}})
    )
    cli(
        "policy",
        "--file",
        str(change),
        *authorized_file(tmp_path, credentials, "compliance")
    )
    cli("cleanup", *authorized_file(tmp_path, credentials, "operator"))
    reopened = client.get("/api/v1/queries/" + follow["query_id"]).json()
    assert reopened.get("understanding") is None


def test_low_match_notice_and_model_unavailable_literal_fallback(desk, monkeypatch):
    client, credentials = desk
    sign_in(client, credentials)
    body = dict(
        question="qzxv_unmapped_992",
        issuer_ids=["alder"],
        as_of_utc="2026-06-01T09:40:00Z",
        display_timezone="UTC",
        source_types=["8-K"],
    )
    result = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "void"}, json=body
    ).json()
    assert result["status"] == "abstained" and result["search_results"] == []
    assert "reliable matches" in result["understanding"]["notice"]
    monkeypatch.delenv("FILINGLENS_SEMANTIC_MODEL")
    response = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "offline"},
        json=dict(body, question="What is full-year revenue guidance?"),
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "answered"
    assert (
        "Semantic search is unavailable" in response.json()["understanding"]["notice"]
    )


def test_explicit_year_followup_replaces_prior_soft_year_and_uses_correct_cells(
    desk, tmp_path
):
    client, credentials = desk
    cli("ingest", "--file", "fixtures/Q2.json")
    source = json.loads(Path("fixtures/Q2.json").read_text())
    source.update(
        evidence_id="HISTORICAL-Q2",
        logical_id="HISTORICAL-Q2",
        content=source["content"]
        .replace("2025", "2024")
        .replace("2026", "2025")
        .replace("<td>12</td>", "<td>15</td>"),
    )
    path = tmp_path / "historic.json"
    path.write_text(json.dumps(source))
    cli("ingest", "--file", str(path))
    sign_in(client, credentials)
    body = dict(
        question="Compare Q2 2026 revenue year over year",
        issuer_ids=["alder"],
        as_of_utc="2026-07-01T12:00:00Z",
        display_timezone="UTC",
        source_types=["10-Q"],
    )
    first = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "current"}, json=body
    ).json()
    assert first["computations"][0]["percent_change"] == "20.00"
    follow = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "explicit-prior"},
        json=dict(
            body, question="what about 2025?", context_query_id=first["query_id"]
        ),
    ).json()
    assert follow["status"] == "answered"
    assert follow["computations"][0]["current"]["period_end"] == "2025-06-30"
    assert follow["computations"][0]["percent_change"] == "50.00"


def test_multiline_quoted_year_survives_relative_followup(desk):
    client, credentials = desk
    sign_in(client, credentials)
    body = dict(
        question='"2026\nrevenue guidance"',
        issuer_ids=["alder"],
        as_of_utc="2026-06-01T09:40:00Z",
        display_timezone="UTC",
        source_types=["8-K"],
    )
    first = client.post(
        "/api/v1/queries", headers={"Idempotency-Key": "multiline-first"}, json=body
    ).json()
    follow = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "multiline-follow"},
        json=dict(
            body, question="what about last year?", context_query_id=first["query_id"]
        ),
    ).json()
    assert follow["status"] == "abstained" and follow["search_results"] == []
    assert '"2026\nrevenue guidance"' in follow["understanding"]["interpreted_question"]


def test_legal_name_prediction_works_for_cik_only_registry_and_separate_user_scope(
    desk, tmp_path
):
    from test_administration import authorized_file

    client, credentials = desk
    cli("seed-demo", *authorized_file(tmp_path, credentials, "compliance"))
    sign_in(client, credentials, "outsider")
    response = client.get(
        "/api/v1/issuers/resolve",
        params={"alias": "Cedar", "as_of_utc": "2026-11-20T18:00:00Z"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["state"] == "suggested"
    assert response.json()["candidates"][0]["issuer"]["issuer_id"] == "cedar"
    assert response.json()["candidates"][0]["alias"] == "0000777777"
    denied = client.get(
        "/api/v1/issuers/resolve",
        params={"alias": "Alder", "as_of_utc": "2026-11-20T18:00:00Z"},
    ).json()
    assert denied["candidates"] == []


def test_conversational_issuer_lookup_uses_local_semantics_and_rejects_sensitive_inputs(
    desk,
):
    client, credentials = desk
    sign_in(client, credentials)
    response = client.get(
        "/api/v1/issuers/resolve",
        params={
            "alias": "show the organization Alpine Systems incorporated",
            "as_of_utc": "2026-06-01T09:40:00Z",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["match_method"] == "semantic"
    assert response.json()["candidates"][0]["issuer"]["issuer_id"] == "alpine"
    assert (
        client.get(
            "/api/v1/issuers/resolve",
            params={"alias": "my client Jane", "as_of_utc": "2026-06-01T09:40:00Z"},
        ).status_code
        == 422
    )
