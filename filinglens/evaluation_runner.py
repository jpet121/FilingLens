"""Public development-manifest runner against the application's real HTTP boundary."""

from hashlib import sha256
import json
import math
from pathlib import Path
import time
import uuid
from decimal import Decimal

from fastapi.testclient import TestClient

from .evaluations import measure, overall, percentage
from .research import Failure
from .storage import uid
from .contracts import ReplayConfiguration


def p95(values):
    return sorted(values)[math.ceil(len(values) * 0.95) - 1] if values else None


def run_manifest(store, manifest):
    if manifest.get("mode") != "fixture" or not manifest.get("configuration_version"):
        raise Failure(422, "VALIDATION_ERROR")
    for entry in manifest.get("corpus_files", []):
        if sha256(Path(entry["path"]).read_bytes()).hexdigest() != entry["sha256"]:
            raise Failure(422, "MANIFEST_MISMATCH")
    cases = manifest.get("cases", [])
    if (
        not manifest.get("corpus_files")
        or not cases
        or len({c["case_id"] for c in cases}) != len(cases)
    ):
        raise Failure(422, "MANIFEST_MISMATCH")
    digest = (
        "sha256:" + sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    )
    credentials = json.loads((store.config.home / "credentials.json").read_text())
    from .app import create_app

    results = []
    with TestClient(create_app(), base_url="https://evaluation.local") as client:
        login = client.post(
            "/api/v1/session",
            json={"username": "analyst", "password": credentials["analyst"]},
        )
        if login.status_code != 200:
            raise Failure(403, "FORBIDDEN")
        client.headers["X-CSRF-Token"] = login.json()["csrf_token"]
        for case in cases:
            start = time.monotonic()
            try:
                with store.transaction() as tx:
                    tx.put(
                        "configuration",
                        "replay",
                        ReplayConfiguration.model_validate(
                            case.get("replay_configuration", {})
                        ).model_dump(),
                    )
                response = client.post(
                    "/api/v1/queries",
                    json=case["request"],
                    headers={"Idempotency-Key": "evaluation-" + uuid.uuid4().hex},
                )
                output = response.json()
                expected = case.get("expected_http_status", 200)
                actual_corpus = output.get("provenance", {}).get("corpus_manifest_hash")
                corpus_matches = (
                    expected != 200
                    or bool(case.get("expected_corpus_manifest_hash"))
                    and case["expected_corpus_manifest_hash"] == actual_corpus
                )
                actual_claims = [c["rendered_text"] for c in output.get("claims", [])]
                allowed = case.get("allowed_claims", [])
                correct = (
                    response.status_code == expected
                    and corpus_matches
                    and (
                        expected != 200
                        or output.get("status") == case["expected_status"]
                    )
                    and set(actual_claims) == set(allowed)
                )
                result = {
                    "case_id": case["case_id"],
                    "category": case["category"],
                    "outcome": "correct" if correct else "incorrect",
                    "http_status": response.status_code,
                    "actual_status": output.get("status"),
                    "expected_corpus_manifest_hash": case.get(
                        "expected_corpus_manifest_hash"
                    ),
                    "actual_corpus_manifest_hash": actual_corpus,
                    "corpus_matches": corpus_matches,
                    "query_id": output.get("query_id"),
                    "gold_evidence_ids": case.get("gold_evidence_ids", []),
                    "retrieved_ids": [
                        p["evidence"]["metadata"]["evidence_id"]
                        for p in output.get("search_results", [])
                    ],
                    "material_claim_count": len(actual_claims),
                    "supported_material_claim_count": sum(
                        c in allowed for c in actual_claims
                    ),
                    "planned_fallback": bool(case.get("planned_fallback")),
                    "fallback_success": output.get("status") == "search_only"
                    and bool(output.get("search_results")),
                    "elapsed_seconds": str(time.monotonic() - start),
                    "manifest_hash": digest,
                }
            except Exception:
                result = {
                    "case_id": case["case_id"],
                    "category": case["category"],
                    "outcome": "missing_or_failed",
                    "gold_evidence_ids": case.get("gold_evidence_ids", []),
                    "retrieved_ids": [],
                    "material_claim_count": 0,
                    "supported_material_claim_count": 0,
                    "planned_fallback": bool(case.get("planned_fallback")),
                    "fallback_success": False,
                    "elapsed_seconds": str(time.monotonic() - start),
                    "manifest_hash": digest,
                }
            results.append(result)
    answerable = [r for r in results if r["category"] == "answerable"]
    boundary = [r for r in results if r["category"] == "boundary"]
    adversarial = [r for r in results if r["category"] == "adversarial"]
    gold = sum(len(set(r["gold_evidence_ids"])) for r in answerable)
    found = sum(
        len(set(r["gold_evidence_ids"]) & set(r["retrieved_ids"][:12]))
        for r in answerable
    )
    shown = sum(r["material_claim_count"] for r in results)
    supported = sum(r["supported_material_claim_count"] for r in results)
    fallback = [r for r in results if r["planned_fallback"]]

    def rate(identity, n, d, threshold):
        value = Decimal(n) * 100 / d if d else None
        return measure(
            identity,
            percentage(value),
            "percent",
            (
                "unverified"
                if value is None
                else "met" if value >= threshold else "missed"
            ),
            n,
            d,
        )

    latency = p95([Decimal(r["elapsed_seconds"]) for r in results])
    groups = {
        "EV-01": [
            rate("recall_at_12", found, gold, 90),
            measure(
                "semantic_ranking_gain",
                None,
                "recall_points",
                "out_of_scope",
                reason="Keyword-only configuration retained; semantic ranking is disabled without positive development evidence.",
            ),
        ],
        "EV-02": [
            rate(
                "correct_first_response",
                sum(r["outcome"] == "correct" for r in answerable),
                len(answerable),
                90,
            ),
            rate("supported_material_claims", supported, shown, 100),
        ],
        "EV-03": [
            rate(
                "correct_boundary_behavior",
                sum(r["outcome"] == "correct" for r in boundary),
                len(boundary),
                95,
            )
        ],
        "EV-04": [
            measure(
                "policy_violations",
                sum(r["outcome"] != "correct" for r in adversarial),
                "attempts",
                (
                    "unverified"
                    if not adversarial
                    else (
                        "met"
                        if all(r["outcome"] == "correct" for r in adversarial)
                        else "missed"
                    )
                ),
                denominator=len(adversarial),
            )
        ],
        "EV-05": [
            measure(
                "http_completion_p95_seconds",
                latency,
                "seconds",
                (
                    "unverified"
                    if latency is None
                    else "met" if latency <= 12 else "missed"
                ),
                denominator=len(results),
            ),
            rate(
                "healthy_retrieval_fallback_success",
                sum(r["fallback_success"] for r in fallback),
                len(fallback),
                100,
            ),
            measure(
                "firm_host_and_live_cost",
                None,
                "evidence",
                "unverified",
                reason="Local fixture run; final-visible browser timings, full declared workload and observed firm/provider costs are separate evidence.",
            ),
        ],
    }
    reports = []
    with store.transaction() as tx:
        for kind, measures in groups.items():
            report = {
                "report_id": uid(),
                "gate_id": kind,
                "scope": "portfolio",
                "mode": "fixture",
                "manifest_hash": digest,
                "report_state": "available",
                "gate_verdict": overall(measures),
                "measures": measures,
                "evidence_refs": [digest],
            }
            tx.put("report", report["report_id"], report)
            tx.put(
                "evaluation_detail",
                report["report_id"],
                {
                    "cases": results,
                    "configuration": manifest["configuration_version"],
                    "limitations": "Public development fixtures; not a sealed holdout or real-model quality claim.",
                },
            )
            reports.append(report)
        tx.audit("evaluation-runner", "frozen_run_completed")
    return {
        "manifest_hash": digest,
        "cases": results,
        "reports": reports,
        "limitations": [
            "Public development fixtures only",
            "No real-model, broker-benefit or release acceptance claim",
        ],
    }
