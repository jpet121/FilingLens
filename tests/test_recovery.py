import json
from conftest import sign_in
from test_claims import ask
from test_ingestion import cli
from test_briefs import submitted_brief, expected
from test_briefs import confirm_claim
import pytest
from pathlib import Path


def test_revocation_filters_warm_queries_briefs_and_denies_replay(desk, tmp_path):
    client, credentials = desk
    brief = submitted_brief(client, credentials)
    sign_in(client, credentials, "supervisor")
    client.post(
        f"/api/v1/briefs/{brief['brief_id']}/review",
        headers={"Idempotency-Key": "accept"},
        json=dict(expected(brief), decision="accepted"),
    )
    sign_in(client, credentials)
    query = ask(client, cutoff="10:00", key="warm").json()
    change = tmp_path / "policy.json"
    change.write_text(json.dumps({"source_id": "news", "changes": {"revoked": True}}))
    secret = tmp_path / "compliance-password"
    secret.write_text(credentials["compliance"])
    cli(
        "policy",
        "--file",
        str(change),
        "--actor",
        "compliance",
        "--password-file",
        str(secret),
    )
    assert client.get("/api/v1/passages/N2").status_code == 403
    reopened = client.get("/api/v1/queries/" + query["query_id"])
    assert "Harbor Ledger" not in reopened.text
    assert all("N2" not in c["evidence_ids"] for c in reopened.json().get("claims", []))
    saved = client.get("/api/v1/briefs/" + brief["brief_id"]).json()
    assert saved["status"] == "superseded"
    assert saved["evidence_validity"] == "revoked"
    assert ask(client, cutoff="10:00", key="warm").status_code == 403


def test_restore_replays_post_backup_revocation_before_reopening(desk, tmp_path):
    client, credentials = desk
    sign_in(client, credentials)
    original = ask(client, cutoff="10:00").json()
    password = tmp_path / "operator-password"
    password.write_text(credentials["operator"])
    backup = tmp_path / "snapshot.enc"
    cli(
        "backup",
        "--file",
        str(backup),
        "--actor",
        "operator",
        "--password-file",
        str(password),
    )
    change = tmp_path / "policy.json"
    change.write_text(
        json.dumps({"source_id": "news", "changes": {"revoked": True, "hold": True}})
    )
    compliance = tmp_path / "compliance-password"
    compliance.write_text(credentials["compliance"])
    cli(
        "policy",
        "--file",
        str(change),
        "--actor",
        "compliance",
        "--password-file",
        str(compliance),
    )
    receipt = cli(
        "restore",
        "--file",
        str(backup),
        "--actor",
        "operator",
        "--password-file",
        str(password),
    )
    assert receipt["state"] == "ready"
    sign_in(client, credentials)
    response = client.get("/api/v1/queries/" + original["query_id"])
    assert "Harbor Ledger" not in response.text
    assert client.get("/api/v1/passages/N2").status_code == 403


@pytest.mark.parametrize("desk", ["before-correction"], indirect=True)
def test_ingested_correction_supersedes_prior_acceptance_without_changing_cutoff(desk):
    client, credentials = desk
    sign_in(client, credentials)
    query = ask(client, cutoff="09:40").json()
    brief = client.post(
        "/api/v1/briefs",
        headers={"Idempotency-Key": "save"},
        json={"query_id": query["query_id"]},
    ).json()
    for claim in brief["answer"]["claims"]:
        confirm_claim(client, brief, claim)
    submitted = client.post(
        f"/api/v1/briefs/{brief['brief_id']}/submit",
        headers={"Idempotency-Key": "submit"},
        json=expected(brief),
    ).json()
    sign_in(client, credentials, "supervisor")
    accepted = client.post(
        f"/api/v1/briefs/{brief['brief_id']}/review",
        headers={"Idempotency-Key": "accept"},
        json=dict(expected(submitted), decision="accepted"),
    ).json()
    assert accepted["status"] == "accepted"
    cli("ingest", "--file", str(Path("fixtures/N2.json")))
    reopened = client.get("/api/v1/briefs/" + brief["brief_id"]).json()
    assert reopened["status"] == "superseded"
    assert reopened["cutoff"]["resolved_utc"] == "2026-06-01T09:40:00Z"
