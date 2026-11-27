"""Measure an explicitly selected private synthetic load runtime; never the demo DB."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--environment", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    settings = json.loads(args.environment.read_text())
    home = Path(settings["FILINGLENS_HOME"])
    if ("load-runtime" not in home.name and home.name != "final-load") or settings.get(
        "FILINGLENS_SCHEMA"
    ) == "filinglens":
        raise SystemExit("Select a separate, explicitly fictional load-runtime/schema.")
    os.environ.update(settings)
    os.environ["FILINGLENS_SEMANTIC_MODEL"] = str(args.model_dir.resolve())
    os.environ["FILINGLENS_WORKER_ENABLED"] = "0"
    prepared = subprocess.run(
        [sys.executable, "-m", "filinglens", "load-fixture", "--documents", "15000"],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    if prepared.returncode:
        raise SystemExit("Synthetic fixture preparation failed.")
    fixture_receipt = json.loads(prepared.stdout)
    credentials = json.loads((home / "credentials.json").read_text())
    with tempfile.NamedTemporaryFile(mode="w", dir=home, delete=False) as handle:
        handle.write(credentials["operator"])
        secret = Path(handle.name)
    try:
        indexed = subprocess.run(
            [
                sys.executable,
                "-m",
                "filinglens",
                "index-search",
                "--actor",
                "operator",
                "--password-file",
                str(secret),
            ],
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        if indexed.returncode:
            raise SystemExit(
                "Load-runtime indexing failed; inspect private operational state."
            )
        index_receipt = json.loads(indexed.stdout)
    finally:
        secret.unlink(missing_ok=True)
    from fastapi.testclient import TestClient
    from filinglens.app import create_app

    def run(index, phase="answer"):
        actor = "analyst" if index == 0 else "analyst" + str(index + 1)
        with TestClient(create_app(), base_url="https://semantic-load.local") as client:
            session = client.post(
                "/api/v1/session",
                json={"username": actor, "password": credentials[actor]},
            )
            if session.status_code != 200:
                return {
                    "actor_id": actor,
                    "status_code": session.status_code,
                    "passed": False,
                }
            client.headers["X-CSRF-Token"] = session.json()["csrf_token"]
            started = time.monotonic()
            response = client.post(
                (
                    "/api/v1/search/suggestions"
                    if phase == "suggestions"
                    else "/api/v1/queries"
                ),
                headers={"Idempotency-Key": "semantic-load-" + uuid.uuid4().hex},
                json={
                    "question": (
                        "where are sal"
                        if phase == "suggestions"
                        else "where are sales expected to land this year?"
                    ),
                    "issuer_ids": ["alder"],
                    "as_of_utc": "2026-06-01T09:40:00Z",
                    "display_timezone": "UTC",
                    "source_types": ["8-K"],
                },
            )
            seconds = time.monotonic() - started
            result = response.json()
            return {
                "actor_id": actor,
                "status_code": response.status_code,
                "status": result.get("status"),
                "seconds": seconds,
                "retrieval_stage": result.get("understanding", {}).get(
                    "retrieval_stage"
                ),
                "claims": len(result.get("claims", [])),
                "suggestions": len(result.get("suggestions", [])),
                "status_reason": result.get("status_reason"),
            }

    warmup = run(0)
    with ThreadPoolExecutor(max_workers=5) as pool:
        rows = list(pool.map(run, range(5)))
    p95 = max(row.get("seconds", float("inf")) for row in rows)
    with ThreadPoolExecutor(max_workers=5) as pool:
        predictions = list(pool.map(lambda index: run(index, "suggestions"), range(5)))
    prediction_p95 = max(row.get("seconds", float("inf")) for row in predictions)
    with TestClient(create_app(), base_url="https://semantic-load.local") as operator:
        session = operator.post(
            "/api/v1/session",
            json={"username": "operator", "password": credentials["operator"]},
        )
        operator.headers["X-CSRF-Token"] = session.json()["csrf_token"]
        state = operator.get("/api/v1/ops/status").json()["control"]
        pause = operator.put(
            "/api/v1/ops/synthesis-control",
            headers={"Idempotency-Key": "semantic-search-phase-" + uuid.uuid4().hex},
            json={
                "expected_version": state["version"],
                "reason": "Declared separate fictional semantic search-only measurement phase",
            },
        )
        if pause.status_code != 200:
            raise SystemExit("Synthetic search-only phase could not be established.")
    with ThreadPoolExecutor(max_workers=5) as pool:
        search_rows = list(pool.map(run, range(5)))
    search_p95 = max(row.get("seconds", float("inf")) for row in search_rows)
    report = {
        "scope": "synthetic engineering HTTP completion only; no firm/acceptance certification",
        "index": index_receipt,
        "documents": fixture_receipt["documents"],
        "fixture_preparation": fixture_receipt,
        "concurrent_distinct_users": 5,
        "method": "nearest-rank P95 of five simultaneous complete HTTP responses; pinned local encoder warmed once",
        "warmup": warmup,
        "rows": rows,
        "p95_seconds": p95,
        "answer_target_seconds": 12,
        "answer_target_met": p95 <= 12
        and all(row["status_code"] == 200 and row.get("claims", 0) > 0 for row in rows),
        "predictions": predictions,
        "prediction_p95_seconds": prediction_p95,
        "prediction_target_seconds": 2,
        "prediction_target_met": prediction_p95 <= 2
        and all(row.get("suggestions", 0) > 0 for row in predictions),
        "search_only_rows": search_rows,
        "search_only_p95_seconds": search_p95,
        "search_only_target_seconds": 2,
        "search_only_target_met": search_p95 <= 2
        and all(row.get("status") == "search_only" for row in search_rows),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2))
    print(json.dumps(report))


if __name__ == "__main__":
    main()
