import json
from pathlib import Path
from conftest import sign_in
from test_ingestion import cli
from test_claims import ask


def authorized_file(tmp_path, credentials, actor):
    path = tmp_path / (actor + "-secret")
    path.write_text(credentials[actor])
    return ["--actor", actor, "--password-file", str(path)]


def test_held_revocation_restricts_reads_and_cleanup_preserves_held_bytes(
    desk, tmp_path
):
    client, credentials = desk
    change = tmp_path / "policy.json"
    change.write_text(
        json.dumps(
            {
                "source_id": "news",
                "changes": {"revoked": True, "retain": False, "hold": True},
            }
        )
    )
    cli(
        "policy",
        "--file",
        str(change),
        *authorized_file(tmp_path, credentials, "compliance")
    )
    result = cli("cleanup", *authorized_file(tmp_path, credentials, "operator"))
    assert result["held_source_versions"] == 2
    assert result["restricted_source_versions"] == 2
    sign_in(client, credentials)
    assert client.get("/api/v1/passages/N2").status_code == 403


def test_critical_isolation_cannot_be_cleared_by_policy_change_alone(desk, tmp_path):
    client, credentials = desk
    incident = tmp_path / "incident.json"
    incident.write_text(
        json.dumps(
            {
                "source_ids": ["news"],
                "scope_unknown": False,
                "surfaces": ["search", "evidence", "brief", "provider"],
            }
        )
    )
    cli(
        "record-incident",
        "--file",
        str(incident),
        *authorized_file(tmp_path, credentials, "operator")
    )
    change = tmp_path / "policy.json"
    change.write_text(json.dumps({"source_id": "news", "changes": {"isolated": False}}))
    cli(
        "policy",
        "--file",
        str(change),
        *authorized_file(tmp_path, credentials, "compliance")
    )
    sign_in(client, credentials)
    assert client.get("/api/v1/passages/N2").status_code == 403
    result = ask(client, cutoff="10:00").json()
    assert result["status_reason"] == "INCIDENT_STOP"
    assert "Harbor Ledger" not in json.dumps(result)
