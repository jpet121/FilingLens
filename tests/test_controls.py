from conftest import sign_in
from test_claims import ask
from fastapi.testclient import TestClient
from filinglens.app import create_app
from test_ingestion import cli
import json
import pytest
import os
from pathlib import Path
import base64
import hashlib
from datetime import datetime, timezone
from cryptography.hazmat.primitives.serialization import load_pem_private_key


def test_only_operator_can_pause_and_stop_survives_application_restart(desk):
    client, credentials = desk
    sign_in(client, credentials)
    assert (
        client.put(
            "/api/v1/ops/synthesis-control",
            headers={"Idempotency-Key": "deny"},
            json={"expected_version": 0, "reason": "Maintenance"},
        ).status_code
        == 403
    )
    sign_in(client, credentials, "operator")
    response = client.put(
        "/api/v1/ops/synthesis-control",
        headers={"Idempotency-Key": "pause"},
        json={"expected_version": 0, "reason": "Maintenance"},
    )
    assert response.status_code == 200, response.text
    with TestClient(create_app(), base_url="https://testserver") as restarted:
        sign_in(restarted, credentials)
        result = ask(restarted).json()
        assert result["status"] == "search_only"
        assert result["status_reason"] == "SYNTHESIS_DISABLED"
        assert len(result["search_results"]) == 2
        assert "claims" not in result


@pytest.mark.parametrize(
    "last,stopped", [("10:10:00Z", True), ("10:10:00.001Z", False)]
)
def test_distinct_rejections_trip_only_inside_inclusive_ten_minute_window(
    desk, tmp_path, last, stopped
):
    client, credentials = desk
    sign_in(client, credentials)
    path = tmp_path / "invalid.json"
    for index, at in enumerate(["10:00:00Z", "10:05:00Z", last]):
        path.write_text(
            json.dumps(
                {
                    "candidate_overrides": {"F1": {"direction": "raised"}},
                    "control_clock": "2026-06-01T" + at,
                }
            )
        )
        cli("replay", "--file", str(path))
        result = ask(client, key=str(index), sources=["8-K"]).json()
    assert (result["status_reason"] == "INCIDENT_STOP") is stopped
    sign_in(client, credentials, "operator")
    state = client.get("/api/v1/ops/status").json()["control"]
    assert (state["state"] == "incident_stop") is stopped


def test_retry_attempts_cannot_exceed_the_five_cent_request_cap(desk, tmp_path):
    client, credentials = desk
    sign_in(client, credentials)
    path = tmp_path / "cost.json"
    path.write_text(
        json.dumps(
            {
                "attempts": [
                    {
                        "status": "transient",
                        "reserve_usd": "0.03",
                        "actual_usd": "0.03",
                    },
                    {"status": "ok", "reserve_usd": "0.03", "actual_usd": "0.03"},
                ]
            }
        )
    )
    cli("replay", "--file", str(path))
    result = ask(client, sources=["8-K"]).json()
    assert result["status"] == "search_only"
    assert result["status_reason"] == "BUDGET_EXHAUSTED"
    sign_in(client, credentials, "operator")
    operations = client.get("/api/v1/ops/status").json()
    assert operations["budget"]["settled_usd"] == "0.03"
    assert operations["budget"]["reserved_usd"] == "0.00"
    assert len(operations["attempts"]) == 1


def test_restoration_rejects_operator_and_arbitrary_receipt_references(desk):
    client, credentials = desk
    sign_in(client, credentials, "operator")
    state = client.put(
        "/api/v1/ops/synthesis-control",
        headers={"Idempotency-Key": "pause"},
        json={"expected_version": 0, "reason": "Maintenance"},
    ).json()
    body = {
        "expected_version": state["version"],
        "incident_id": state["incident_id"],
        "evidence": {
            "reproducer_ref": "fake",
            "adjacent_boundary_refs": ["fake"],
            "critical_regression_refs": ["fake"],
            "rights_check_refs": ["fake"],
            "restored_behavior_ref": "fake",
        },
    }
    assert (
        client.post(
            "/api/v1/ops/synthesis-restore",
            headers={"Idempotency-Key": "deny"},
            json=body,
        ).status_code
        == 403
    )
    sign_in(client, credentials, "owner")
    assert (
        client.post(
            "/api/v1/ops/synthesis-restore",
            headers={"Idempotency-Key": "fake"},
            json=body,
        ).status_code
        == 422
    )


def test_owner_restores_only_with_signed_current_category_bound_receipts(
    desk, tmp_path
):
    client, credentials = desk
    sign_in(client, credentials, "operator")
    state = client.put(
        "/api/v1/ops/synthesis-control",
        headers={"Idempotency-Key": "pause"},
        json={"expected_version": 0, "reason": "Rehearsal"},
    ).json()
    context = cli("proof-context")
    private = load_pem_private_key(
        (Path(os.environ["FILINGLENS_HOME"]) / "approval-private.key").read_bytes(),
        password=None,
    )
    receipts = []
    for category in [
        "reproducer",
        "adjacent_boundary",
        "critical_regression",
        "rights_check",
        "restored_behavior",
    ]:
        evidence = tmp_path / (category + ".txt")
        evidence.write_text(
            "Known passing signed approval fixture; not production regression evidence."
        )
        receipt = dict(
            context,
            receipt_id=category,
            category=category,
            verdict="PASS",
            mode="fixture",
            evidence_path=str(evidence),
            evidence_sha256=hashlib.sha256(evidence.read_bytes()).hexdigest(),
            checked_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        )
        receipt["signature"] = base64.b64encode(
            private.sign(
                json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode()
            )
        ).decode()
        receipts.append(receipt)
    path = tmp_path / "receipts.json"
    path.write_text(json.dumps(receipts))
    cli("proof-import", "--file", str(path))
    sign_in(client, credentials, "owner")
    result = client.post(
        "/api/v1/ops/synthesis-restore",
        headers={"Idempotency-Key": "restore"},
        json={
            "expected_version": state["version"],
            "incident_id": state["incident_id"],
            "evidence": {
                "reproducer_ref": "reproducer",
                "adjacent_boundary_refs": ["adjacent_boundary"],
                "critical_regression_refs": ["critical_regression"],
                "rights_check_refs": ["rights_check"],
                "restored_behavior_ref": "restored_behavior",
            },
        },
    )
    assert result.status_code == 200, result.text
    assert result.json()["state"] == "enabled"


@pytest.mark.parametrize(
    "field,value,expected",
    [
        ("input_tokens", 8000, "answered"),
        ("input_tokens", 8001, "search_only"),
        ("visible_output_tokens", 1200, "answered"),
        ("visible_output_tokens", 1201, "search_only"),
        ("reserve_usd", "0.05", "answered"),
        ("reserve_usd", "0.05000001", "search_only"),
    ],
)
def test_exact_provider_limits_and_one_unit_over(
    desk, tmp_path, field, value, expected
):
    client, credentials = desk
    sign_in(client, credentials)
    path = tmp_path / "limit.json"
    attempt = {"status": "ok", field: value}
    path.write_text(json.dumps({"attempts": [attempt]}))
    cli("replay", "--file", str(path))
    response = ask(client, sources=["8-K"])
    assert response.status_code == 200, response.text
    assert response.json()["status"] == expected


def test_concurrent_reservations_keep_monthly_spend_exact_and_idempotent(
    desk, tmp_path
):
    from concurrent.futures import ThreadPoolExecutor

    client, credentials = desk
    path = tmp_path / "near-monthly.json"
    path.write_text(
        json.dumps(
            {
                "carried_fixture_spend_usd": "99.95",
                "attempts": [
                    {
                        "status": "ok",
                        "reserve_usd": "0.03",
                        "actual_usd": "0.03",
                        "delay_seconds": 0.4,
                    }
                ],
            }
        )
    )
    cli("replay", "--file", str(path))

    def request(actor):
        with TestClient(create_app(), base_url="https://testserver") as browser:
            sign_in(browser, credentials, actor)
            response = ask(browser, sources=["8-K"])
            replay = ask(browser, sources=["8-K"])
            assert response.json()["query_id"] == replay.json()["query_id"]
            return response.json()["status"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(request, ["analyst", "analyst2"]))
    assert sorted(statuses) == ["answered", "search_only"]
    sign_in(client, credentials, "operator")
    result = client.get("/api/v1/ops/status").json()
    assert result["budget"]["settled_usd"] == "99.98"
    assert result["budget"]["reserved_usd"] == "0.00"
    assert len(result["attempts"]) == 2  # opening balance and one charged request
