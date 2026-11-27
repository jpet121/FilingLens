import json
from test_ingestion import cli
import pytest
import subprocess
import sys
from pathlib import Path
import hashlib
from conftest import sign_in


def test_ev06_preserves_missing_arm_denominator_and_d05_sensitivity(desk, tmp_path):
    path = tmp_path / "sessions.json"
    path.write_text(
        json.dumps(
            {
                "kind": "EV-06",
                "mode": "fixture",
                "assignments": [
                    {"id": "one", "manual_minutes": "20", "assisted_minutes": "10"},
                    {"id": "two", "manual_minutes": "10", "assisted_minutes": "8"},
                    {
                        "id": "three",
                        "manual_minutes": "10",
                        "assisted_minutes": None,
                        "missing_reason": "No assisted result",
                    },
                ],
            }
        )
    )
    result = cli("evaluate", "--file", str(path))
    measures = {m["metric_id"]: m for m in result["report"]["measures"]}
    assert measures["time_primary"]["value"] == "35.00"
    assert (
        measures["time_primary"]["numerator"] == 2
        and measures["time_primary"]["denominator"] == 3
    )
    assert measures["time_sensitivity"]["value"] == "20.00"
    assert measures["assisted_failures"]["value"] == "1"
    assert result["details"]["general_time_saving_claim"] is False
    assert result["report"]["mode"] == "fixture"


def test_ev06_does_not_round_a_missed_threshold_into_a_pass(desk, tmp_path):
    path = tmp_path / "boundary.json"
    path.write_text(
        json.dumps(
            {
                "kind": "EV-06",
                "mode": "fixture",
                "assignments": [
                    {
                        "id": "boundary",
                        "manual_minutes": "10",
                        "assisted_minutes": "7.00001",
                        "brief_complete": True,
                        "manual_corrections": 0,
                        "assisted_corrections": 0,
                    }
                ],
            }
        )
    )
    result = cli("evaluate", "--file", str(path))
    metric = next(
        m for m in result["report"]["measures"] if m["metric_id"] == "time_primary"
    )
    assert metric["verdict"] == "missed"


@pytest.mark.parametrize(
    "variant,verdict,completed",
    [("clean", "met", 24), ("missing", "unverified", 23), ("critical", "missed", 24)],
)
def test_ev07_completion_and_critical_error_rules(
    desk, tmp_path, variant, verdict, completed
):
    rows = []
    for index in range(24):
        manual = {"ratings": [[2, 1, 1, 1], [2, 1, 1, 1]], "critical": False}
        assisted = {
            "ratings": [[2, 2, 1, 1], [2, 2, 1, 1]],
            "critical": variant == "critical" and index == 23,
        }
        rows.append(
            {
                "id": str(index),
                "broker_id": "broker-" + str(index // 4),
                "manual": manual,
                "assisted": None if variant == "missing" and index == 23 else assisted,
            }
        )
    path = tmp_path / "rationales.json"
    path.write_text(
        json.dumps({"kind": "EV-07", "mode": "fixture", "assignments": rows})
    )
    result = cli("evaluate", "--file", str(path))
    assert result["report"]["gate_verdict"] == verdict
    assert result["details"]["completed_pairs"] == completed
    assert result["details"]["assigned_pairs"] == 24
    assert result["details"]["improvement_claim"] is False
    if variant == "clean":
        measures = {m["metric_id"]: m for m in result["report"]["measures"]}
        assert measures["paired_gain"]["value"] == "1.00"
        assert measures["assisted_mean"]["value"] == "6.00"


@pytest.mark.parametrize(
    "search,verdict", [("2.00", "met"), ("2.01", "missed"), (None, "unverified")]
)
def test_operating_gate_distinguishes_completeness_from_target_attainment(
    desk, tmp_path, search, verdict
):
    values = {
        "search_p95_seconds": search,
        "answer_p95_seconds": "12",
        "deadline_seconds": "15",
        "request_spend_usd": "0.05",
        "monthly_spend_usd": "100",
        "freshness_percent": "95",
        "fully_operational_percent": "99.5",
        "rpo_hours": "24",
        "rto_hours": "4",
        "source_requests_per_second": "5",
        "fallback_success_percent": "100",
        "policy_violations": "0",
        "poll_interval_minutes": "15",
        "input_characters": "2000",
        "evidence_passages": "12",
        "input_tokens": "8000",
        "output_tokens": "1200",
        "accessibility_findings": "0",
    }
    manifest = {
        "host": "declared-fixture-host",
        "policy": "fixture-policy-v1",
        "staffed_window": "fixture staffed period",
        "browser_versions": {"Chrome": "fixture", "Edge": "fixture"},
        "documents": 15000,
        "concurrent_users": 5,
        "screen_reader_evidence_ref": "fixture-manual-receipt",
        "metric_methods": "frozen-v1",
    }
    path = tmp_path / "operating.json"
    path.write_text(
        json.dumps(
            {
                "kind": "AC-035",
                "mode": "fixture",
                "manifest": manifest,
                "metrics": {
                    k: {"value": v, "denominator": 100, "evidence_ref": "fixture-" + k}
                    for k, v in values.items()
                },
            }
        )
    )
    result = cli("evaluate", "--file", str(path))
    assert result["report"]["gate_verdict"] == verdict
    assert result["details"]["report_complete"] is (search is not None)


def test_frozen_evaluation_runs_real_http_cases_and_rejects_changed_source_hash(
    desk, tmp_path
):
    client, credentials = desk
    source = Path("fixtures/F1.json").resolve()
    case = {
        "case_id": "filing-positive",
        "expected_corpus_manifest_hash": "sha256:bcb8d8b1f2749be7e93ef679e5393e77f39917385b47dea80de9b5c8f9661bc7",
        "category": "answerable",
        "request": {
            "question": "What is full-year guidance?",
            "issuer_ids": ["alder"],
            "as_of_utc": "2026-06-01T09:40:00Z",
            "display_timezone": "UTC",
            "source_types": ["8-K"],
        },
        "expected_status": "answered",
        "gold_evidence_ids": ["F1"],
        "allowed_claims": [
            "Management reaffirmed full-year revenue guidance, assuming timely renewal of the supply contract."
        ],
    }
    manifest = {
        "mode": "fixture",
        "configuration_version": "development-v1",
        "corpus_files": [
            {
                "path": str(source),
                "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            }
        ],
        "cases": [case],
    }
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest))
    run = cli("eval-run", "--file", str(path))
    assert run["cases"][0]["outcome"] == "correct"
    assert {r["gate_id"] for r in run["reports"]} == {
        "EV-01",
        "EV-02",
        "EV-03",
        "EV-04",
        "EV-05",
    }
    sign_in(client, credentials, "owner")
    assert len(client.get("/api/v1/evaluations/reports").json()["reports"]) == 5
    manifest["corpus_files"][0]["sha256"] = "0" * 64
    path.write_text(json.dumps(manifest))
    bad = subprocess.run(
        [sys.executable, "-m", "filinglens", "eval-run", "--file", str(path)],
        capture_output=True,
        text=True,
    )
    assert bad.returncode != 0
    assert "MANIFEST_MISMATCH" in bad.stderr
