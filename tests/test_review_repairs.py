import json
import os
from pathlib import Path
import subprocess
import sys
from conftest import sign_in
from test_claims import ask
from test_ingestion import cli
from test_administration import authorized_file


def test_unrelated_millions_text_cannot_supply_a_table_unit(desk, tmp_path):
    raw = Path("fixtures/revenue.html").read_text(encoding="utf-8")
    raw = raw.replace("USD in millions", "USD in thousands").replace(
        "</body>", "<aside>Unrelated metrics: USD in millions.</aside></body>"
    )
    path = tmp_path / "units.html"
    path.write_text(raw, encoding="utf-8")
    result = cli("parse", "--file", str(path))
    assert result["calculation"] is None
    assert result["gap"] is not None


def test_unrecognized_material_subquestion_keeps_a_partial_status(desk):
    client, credentials = desk
    sign_in(client, credentials)
    result = ask(
        client,
        question="What is full-year revenue guidance and dividend policy?",
        sources=["8-K"],
    ).json()
    assert result["status"] == "partial"
    assert result["claims"] and any(
        "dividend" in gap["message"].lower() for gap in result["gaps"]
    )


def test_operations_does_not_expose_attempt_evidence_ids(desk):
    client, credentials = desk
    sign_in(client, credentials)
    assert ask(client, sources=["8-K"]).status_code == 200
    sign_in(client, credentials, "operator")
    result = client.get("/api/v1/ops/status").json()
    assert result["attempts"] and all(
        attempt["evidence_ids"] == [] for attempt in result["attempts"]
    )


def test_truncated_external_ledger_cannot_reopen_an_old_snapshot(desk, tmp_path):
    client, credentials = desk
    snapshot = tmp_path / "snapshot.enc"
    cli(
        "backup",
        "--file",
        str(snapshot),
        *authorized_file(tmp_path, credentials, "operator"),
    )
    path = tmp_path / "revoke.json"
    path.write_text(json.dumps({"source_id": "news", "changes": {"revoked": True}}))
    cli(
        "policy",
        "--file",
        str(path),
        *authorized_file(tmp_path, credentials, "compliance"),
    )
    ledger = Path(os.environ["FILINGLENS_HOME"]) / "external/controls.log"
    lines = ledger.read_bytes().splitlines(keepends=True)
    ledger.write_bytes(b"".join(lines[:-1]))
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "filinglens",
            "restore",
            "--file",
            str(snapshot),
            *authorized_file(tmp_path, credentials, "operator"),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    sign_in(client, credentials)
    assert ask(client).status_code == 503


def test_database_outage_returns_a_typed_error_without_connection_details(
    desk, monkeypatch
):
    from fastapi.testclient import TestClient
    from filinglens.app import create_app

    monkeypatch.setenv(
        "FILINGLENS_DSN",
        "host=127.0.0.1 port=55999 dbname=filinglens user=unavailable connect_timeout=1 sslmode=require",
    )
    with TestClient(create_app(), base_url="https://testserver") as unavailable:
        response = unavailable.post(
            "/api/v1/session",
            json={"username": "analyst", "password": "not-a-real-password"},
        )
    assert response.status_code == 503
    assert response.json()["error_code"] == "UNAVAILABLE"
    assert "55999" not in response.text and "not-a-real-password" not in response.text


import pytest


@pytest.mark.parametrize(
    "period", ["Q1", "Q3", "Q5", "third-quarter", "fourth quarter", "year-to-date"]
)
def test_unsupported_requested_period_cannot_render_the_q2_comparison(desk, period):
    client, credentials = desk
    cli("ingest", "--file", "fixtures/Q2.json")
    sign_in(client, credentials)
    response = client.post(
        "/api/v1/queries",
        headers={"Idempotency-Key": "wrong-period"},
        json={
            "question": f"What is {period} revenue year-over-year change?",
            "issuer_ids": ["alder"],
            "as_of_utc": "2026-08-01T12:00:00Z",
            "display_timezone": "UTC",
            "source_types": ["10-Q"],
        },
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "abstained" and result["computations"] == []
    assert result["claims"] == [] and result["gaps"]


def test_compliance_can_import_the_selected_universe_without_granting_operator_source_rights(
    desk, tmp_path
):
    client, credentials = desk
    manifest = tmp_path / "universe.json"
    manifest.write_text(
        json.dumps(
            {
                "issuers": [
                    {
                        "issuer_id": "alder",
                        "cik": "0000123456",
                        "legal_name": "Alder Systems",
                    },
                    {
                        "issuer_id": "alpine",
                        "cik": "0000654321",
                        "legal_name": "Alpine Systems",
                    },
                    {
                        "issuer_id": "cedar",
                        "cik": "0000666666",
                        "legal_name": "Cedar Development",
                    },
                ],
                "aliases": [
                    {
                        "issuer_id": "cedar",
                        "alias": "0000666666",
                        "effective_from": "2000-01-01T00:00:00Z",
                        "effective_until": None,
                    },
                    {
                        "issuer_id": "cedar",
                        "alias": "CDR",
                        "effective_from": "2000-01-01T00:00:00Z",
                        "effective_until": None,
                    },
                ],
                "grants": {"analyst": ["alder", "alpine", "cedar"]},
            }
        )
    )
    snapshot = tmp_path / "before-universe.enc"
    cli(
        "backup",
        "--file",
        str(snapshot),
        *authorized_file(tmp_path, credentials, "operator"),
    )
    cli(
        "import-universe",
        "--file",
        str(manifest),
        *authorized_file(tmp_path, credentials, "compliance"),
    )
    cli(
        "restore",
        "--file",
        str(snapshot),
        *authorized_file(tmp_path, credentials, "operator"),
    )
    sign_in(client, credentials)
    assert "Cedar Development" in client.get("/ui/research").text
    resolved = client.get(
        "/api/v1/issuers/resolve",
        params={"alias": "CDR", "as_of_utc": "2026-06-01T10:00:00Z"},
    ).json()
    assert (
        resolved["state"] == "exact"
        and resolved["candidates"][0]["issuer"]["issuer_id"] == "cedar"
    )
    sign_in(client, credentials, "operator")
    assert client.get("/api/v1/session").json()["actor"]["issuers"] == []
    denied = subprocess.run(
        [
            sys.executable,
            "-m",
            "filinglens",
            "import-universe",
            "--file",
            str(manifest),
            *authorized_file(tmp_path, credentials, "operator"),
        ],
        capture_output=True,
        text=True,
    )
    assert denied.returncode != 0


def test_empty_alias_end_is_rejected_before_import(desk, tmp_path):
    client, credentials = desk
    path = tmp_path / "bad-alias.json"
    path.write_text(
        json.dumps(
            {
                "issuers": [
                    {
                        "issuer_id": "alder",
                        "cik": "0000123456",
                        "legal_name": "Alder Systems",
                    },
                    {
                        "issuer_id": "alpine",
                        "cik": "0000654321",
                        "legal_name": "Alpine Systems",
                    },
                    {
                        "issuer_id": "cedar",
                        "cik": "0000666666",
                        "legal_name": "Cedar Development",
                    },
                ],
                "aliases": [
                    {
                        "issuer_id": "cedar",
                        "alias": "0000666666",
                        "effective_from": "2000-01-01T00:00:00Z",
                        "effective_until": "",
                    }
                ],
                "grants": {},
            }
        )
    )
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "filinglens",
            "import-universe",
            "--file",
            str(path),
            *authorized_file(tmp_path, credentials, "compliance"),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    sign_in(client, credentials)
    response = client.get(
        "/api/v1/issuers/resolve",
        params={"alias": "0000666666", "as_of_utc": "2026-06-01T10:00:00Z"},
    )
    assert response.status_code == 200 and response.json()["state"] == "no_match"


def test_twenty_selected_issuers_can_replace_the_two_development_seeds(desk, tmp_path):
    client, credentials = desk
    issuers = [
        {
            "issuer_id": f"selected-{i}",
            "cik": str(9000000000 + i),
            "legal_name": f"Fictional Selected Issuer {i}",
        }
        for i in range(20)
    ]
    aliases = [
        {
            "issuer_id": item["issuer_id"],
            "alias": item["cik"],
            "effective_from": "2000-01-01T00:00:00Z",
            "effective_until": None,
        }
        for item in issuers
    ]
    path = tmp_path / "twenty.json"
    path.write_text(
        json.dumps(
            {
                "issuers": issuers,
                "aliases": aliases,
                "grants": {"analyst": [item["issuer_id"] for item in issuers]},
            }
        )
    )
    result = cli(
        "import-universe",
        "--file",
        str(path),
        *authorized_file(tmp_path, credentials, "compliance"),
    )
    assert result["issuer_count"] == 20
    sign_in(client, credentials)
    page = client.get("/ui/research").text
    assert "Fictional Selected Issuer 19" in page and "Alder Systems" not in page
    assert len(client.get("/api/v1/session").json()["actor"]["issuers"]) == 20
    assert client.get("/api/v1/passages/F1").status_code == 403


@pytest.mark.parametrize("desk", ["before-correction"], indirect=True)
def test_mid_ingestion_failure_rolls_back_then_concurrent_redelivery_commits_once(desk):
    import stat
    from concurrent.futures import ThreadPoolExecutor

    client, credentials = desk
    ledger = Path(os.environ["FILINGLENS_HOME"]) / "external/controls.log"
    ledger.chmod(stat.S_IREAD)
    try:
        failed = subprocess.run(
            [
                sys.executable,
                "-m",
                "filinglens",
                "ingest",
                "--file",
                "fixtures/N2.json",
            ],
            capture_output=True,
            text=True,
        )
    finally:
        ledger.chmod(stat.S_IREAD | stat.S_IWRITE)
    assert failed.returncode != 0 and "PermissionError" in failed.stderr
    sign_in(client, credentials)
    before = ask(client, cutoff="10:00", key="before-retry").json()
    assert sorted(
        item["evidence"]["metadata"]["evidence_id"] for item in before["search_results"]
    ) == ["F1", "N1"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(lambda _: cli("ingest", "--file", "fixtures/N2.json"), range(2))
        )
    assert results[0] == results[1]
    after = ask(client, cutoff="10:00", key="after-retry").json()
    assert sorted(
        item["evidence"]["metadata"]["evidence_id"] for item in after["search_results"]
    ) == ["F1", "N2"]
    sign_in(client, credentials, "compliance")
    events = client.get("/api/v1/audit/events").json()["events"]
    assert (
        len(
            [
                event
                for event in events
                if event["action"] == "ingested" and event["trace_id"] == "N2"
            ]
        )
        == 1
    )
