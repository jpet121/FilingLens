import json
from pathlib import Path
import subprocess
import sys

import pytest
from conftest import sign_in


def cli(*args):
    result = subprocess.run(
        [sys.executable, "-m", "filinglens", *args], text=True, capture_output=True
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


@pytest.mark.parametrize(
    "alias,state,count",
    [("0000123456", "exact", 1), ("SYS", "ambiguous", 2), ("OLD", "inactive", 0)],
)
def test_dated_alias_resolution_never_silently_selects_an_issuer(
    desk, alias, state, count
):
    client, credentials = desk
    sign_in(client, credentials)
    response = client.get(
        "/api/v1/issuers/resolve",
        params={"alias": alias, "as_of_utc": "2026-06-01T09:40:00Z"},
    )
    assert response.status_code == 200
    assert response.json()["state"] == state
    assert len(response.json()["candidates"]) == count


def test_two_workers_share_the_rolling_source_send_cap(desk, tmp_path):
    client, credentials = desk
    base = json.loads(Path("fixtures/F1.json").read_text())
    for index in range(6):
        record = dict(base, evidence_id=f"paced-{index}", logical_id=f"paced-{index}")
        path = tmp_path / f"job-{index}.json"
        path.write_text(
            json.dumps(
                {"source_id": "edgar", "responses": [{"status": 200, "record": record}]}
            )
        )
        cli("enqueue", "--file", str(path))
    first = cli("work", "--at", "2026-06-01T11:00:00Z")
    second = cli("work", "--at", "2026-06-01T11:00:00Z")
    assert first["sent"] + second["sent"] == 5
    assert cli("work", "--at", "2026-06-01T11:00:01Z")["sent"] == 1


def test_retry_after_defers_only_the_affected_source_and_bad_records_quarantine(
    desk, tmp_path
):
    client, credentials = desk
    record = dict(
        json.loads(Path("fixtures/F1.json").read_text()),
        evidence_id="retried",
        logical_id="retried",
    )
    path = tmp_path / "retry.json"
    path.write_text(
        json.dumps(
            {
                "source_id": "edgar",
                "responses": [
                    {"status": 429, "retry_after_seconds": 5},
                    {"status": 200, "record": record},
                ],
            }
        )
    )
    queued = cli("enqueue", "--file", str(path))
    assert cli("work", "--at", "2026-06-01T11:00:00Z")["sent"] == 1
    assert cli("work", "--at", "2026-06-01T11:00:04Z")["sent"] == 0
    assert cli("work", "--at", "2026-06-01T11:00:05Z")["sent"] == 1
    sign_in(client, credentials, "operator")
    jobs = client.get("/api/v1/ops/status").json()["jobs"]
    assert (
        next(j for j in jobs if j["job_id"] == queued["job_id"])["status"]
        == "completed"
    )
    bad = tmp_path / "bad.json"
    bad.write_text(
        json.dumps(
            {
                "source_id": "edgar",
                "responses": [
                    {
                        "status": 200,
                        "record": dict(record, evidence_id="bad", item_id="missing"),
                    }
                ],
            }
        )
    )
    identity = cli("enqueue", "--file", str(bad))["job_id"]
    cli("work", "--at", "2026-06-01T11:00:06Z")
    jobs = client.get("/api/v1/ops/status").json()["jobs"]
    job = next(j for j in jobs if j["job_id"] == identity)
    assert job["status"] == "quarantined" and job["retry_eligible"] is False


def test_running_application_processes_queued_work_without_another_cli_command(
    desk, tmp_path, monkeypatch
):
    import time
    from fastapi.testclient import TestClient
    from filinglens.app import create_app

    client, credentials = desk
    record = dict(
        json.loads(Path("fixtures/F1.json").read_text()),
        evidence_id="background",
        logical_id="background",
    )
    path = tmp_path / "background.json"
    path.write_text(
        json.dumps(
            {"source_id": "edgar", "responses": [{"status": 200, "record": record}]}
        )
    )
    job = cli("enqueue", "--file", str(path))["job_id"]
    monkeypatch.setenv("FILINGLENS_WORKER_ENABLED", "1")
    with TestClient(create_app(), base_url="https://testserver") as running:
        sign_in(running, credentials, "operator")
        for _ in range(40):
            jobs = running.get("/api/v1/ops/status").json()["jobs"]
            state = next(j for j in jobs if j["job_id"] == job)["status"]
            if state == "completed":
                break
            time.sleep(0.1)
        assert state == "completed"
