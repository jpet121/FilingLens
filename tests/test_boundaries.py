import json
import os
from pathlib import Path
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from filinglens.app import create_app
from conftest import sign_in
from test_claims import ask
from test_ingestion import cli
from test_administration import authorized_file


@pytest.mark.parametrize("size,status", [(2000, 200), (2001, 422)])
def test_question_character_limit_is_exact(desk, size, status):
    client, credentials = desk
    sign_in(client, credentials)
    response = ask(client, question="guidance " + ("x" * (size - 9)))
    assert response.status_code == status
    if status == 422:
        assert response.json()["field_errors"][0]["code"] == "MAX_LENGTH_EXCEEDED"
        assert response.json()["field_errors"][0]["limit"] == 2000


@pytest.mark.parametrize("desk", ["reduced"], indirect=True)
def test_reduced_archive_never_reconstructs_missing_original(desk):
    client, credentials = desk
    sign_in(client, credentials)
    early = ask(client, cutoff="09:30").json()
    assert early["status"] == "abstained"
    assert any(g["kind"] == "missing_version_interval" for g in early["gaps"])
    assert "Alder Systems raised its full-year revenue guidance." not in json.dumps(
        early
    )
    current = ask(client, cutoff="10:00", key="current").json()
    assert current["status"] == "answered"
    assert current["labeled_history"] == []
    assert any(
        "N2" in c["evidence_ids"] and c["claim_type"] == "publisher_report"
        for c in current["claims"]
    )


def test_account_removal_invalidates_existing_session(desk, tmp_path):
    client, credentials = desk
    sign_in(client, credentials)
    path = tmp_path / "remove.json"
    path.write_text(json.dumps({"actor_id": "analyst", "active": False}))
    cli(
        "remove-account",
        "--file",
        str(path),
        *authorized_file(tmp_path, credentials, "operator")
    )
    assert ask(client).status_code == 401


def test_unknown_external_control_state_fences_research(desk):
    client, credentials = desk
    sign_in(client, credentials)
    ledger = Path(os.environ["FILINGLENS_HOME"]) / "external/controls.log"
    with ledger.open("ab") as handle:
        handle.write(b"not-a-valid-encrypted-control\n")
    response = ask(client)
    assert response.status_code == 503
    assert "source" not in response.text.lower()


def test_inflight_result_rechecks_operator_stop_before_serving(desk, tmp_path):
    operator, credentials = desk
    sign_in(operator, credentials, "operator")
    path = tmp_path / "slow.json"
    path.write_text(json.dumps({"attempts": [{"status": "ok", "delay_seconds": 2}]}))
    cli("replay", "--file", str(path))

    def request():
        with TestClient(create_app(), base_url="https://testserver") as researcher:
            sign_in(researcher, credentials)
            return ask(researcher, sources=["8-K"]).json()

    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(request)
        for _ in range(100):
            if operator.get("/api/v1/ops/status").json()["attempts"]:
                break
            time.sleep(0.02)
        pause = operator.put(
            "/api/v1/ops/synthesis-control",
            headers={"Idempotency-Key": "pause"},
            json={"expected_version": 0, "reason": "In-flight safety rehearsal"},
        )
        assert pause.status_code == 200
        result = future.result()
    assert (
        result["status"] == "search_only"
        and result["status_reason"] == "SYNTHESIS_DISABLED"
    )
    assert "claims" not in result


def test_actual_replay_delay_returns_fallback_within_the_whole_request_deadline(
    desk, tmp_path
):
    client, credentials = desk
    sign_in(client, credentials)
    path = tmp_path / "timeout.json"
    path.write_text(json.dumps({"attempts": [{"status": "ok", "delay_seconds": 16}]}))
    cli("replay", "--file", str(path))
    started = time.monotonic()
    result = ask(client, sources=["8-K"]).json()
    elapsed = time.monotonic() - started
    assert result["status_reason"] == "DEADLINE_EXCEEDED"
    assert elapsed <= 15


def test_supported_subquestion_does_not_hide_an_unsupported_metric(desk):
    client, credentials = desk
    sign_in(client, credentials)
    result = ask(
        client, question="What is the full-year guidance and EBITDA?", sources=["8-K"]
    ).json()
    assert result["status"] == "partial"
    assert result["claims"] and any("EBITDA" in g["message"] for g in result["gaps"])
