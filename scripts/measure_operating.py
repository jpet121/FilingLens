"""Reproducible local 15,000-document / five-user engineering measurement.

Run in a fresh configured runtime; generated sources are explicitly fictional.
HTTP completion timings do not substitute for browser final-visible or firm observations.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
import time
import uuid

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from filinglens.app import create_app
from filinglens.storage import Config


def main():
    result = subprocess.run(
        [sys.executable, "-m", "filinglens", "load-fixture", "--documents", "15000"],
        capture_output=True,
        text=True,
    )
    if result.returncode:
        print(result.stderr, file=sys.stderr)
        return 1
    config = Config.environment()
    credentials = json.loads((config.home / "credentials.json").read_text())

    workload = {
        "host": platform.platform(),
        "python": platform.python_version(),
        "documents": 15000,
        "concurrent_users": 5,
        "phases": ["answer", "search_only"],
        "metric_methods": "HTTP request arrival to complete JSON body, nearest-rank P95 of five simultaneous requests per phase",
        "policy": "seeded edgar/news rights; five distinct analyst accounts; synthesis disabled by separate Operator for search phase",
        "source_distribution": "Fictional generated revenue-noise passages plus public development fixtures; not representative firm content",
        "targets": {"answer_http_p95_seconds": 12, "search_http_p95_seconds": 2},
        "declared_at": datetime.now(timezone.utc).isoformat(),
    }
    Path("evidence/operating-workload.json").write_text(json.dumps(workload, indent=2))

    def run(index):
        with TestClient(create_app(), base_url="https://load.local") as client:
            actor = "analyst" if index == 0 else "analyst" + str(index + 1)
            session = client.post(
                "/api/v1/session",
                json={"username": actor, "password": credentials[actor]},
            ).json()
            client.headers["X-CSRF-Token"] = session["csrf_token"]
            started = time.monotonic()
            response = client.post(
                "/api/v1/queries",
                headers={"Idempotency-Key": "load-" + uuid.uuid4().hex},
                json={
                    "question": "What is the full-year revenue guidance?",
                    "issuer_ids": ["alder"],
                    "as_of_utc": "2026-06-01T10:00:00Z",
                    "display_timezone": "UTC",
                    "source_types": ["8-K", "news"],
                },
            )
            return {
                "actor_id": actor,
                "status_code": response.status_code,
                "status": response.json().get("status"),
                "seconds": time.monotonic() - started,
                "query_id": response.json().get("query_id"),
                "corpus_manifest_hash": response.json()
                .get("provenance", {})
                .get("corpus_manifest_hash"),
            }

    with ThreadPoolExecutor(max_workers=5) as pool:
        rows = list(pool.map(run, range(5)))
    p95 = sorted(r["seconds"] for r in rows)[math.ceil(len(rows) * 0.95) - 1]
    with TestClient(create_app(), base_url="https://load.local") as operator:
        session = operator.post(
            "/api/v1/session",
            json={"username": "operator", "password": credentials["operator"]},
        ).json()
        operator.headers["X-CSRF-Token"] = session["csrf_token"]
        state = operator.get("/api/v1/ops/status").json()["control"]
        pause = operator.put(
            "/api/v1/ops/synthesis-control",
            headers={"Idempotency-Key": "load-search-phase"},
            json={
                "expected_version": state["version"],
                "reason": "Declared local search-only measurement phase",
            },
        )
        pause.raise_for_status()
    with ThreadPoolExecutor(max_workers=5) as pool:
        search_rows = list(pool.map(run, range(5)))
    search_p95 = sorted(row["seconds"] for row in search_rows)[
        math.ceil(len(search_rows) * 0.95) - 1
    ]
    receipt = {
        "host": platform.platform(),
        "python": platform.python_version(),
        "documents": 15000,
        "concurrent_users": 5,
        "source_distribution": "Fictional generated revenue-noise passages plus public worked development cases; not a representative firm corpus.",
        "measurement": "HTTP request arrival through complete JSON body; five simultaneous requests",
        "requests": rows,
        "http_p95_seconds": p95,
        "search_requests": search_rows,
        "search_http_p95_seconds": search_p95,
        "search_http_target_met": search_p95 <= 2,
        "workload_ref": "evidence/operating-workload.json",
        "answer_http_target_met": p95 <= 12,
        "final_visible_browser_target": "UNVERIFIED",
        "staffed_availability": "UNVERIFIED",
        "real_provider_spend": "UNVERIFIED",
        "at": datetime.now(timezone.utc).isoformat(),
    }
    path = Path("evidence/operating-load.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(receipt, indent=2))
    print(
        json.dumps(
            {
                "p95_seconds": p95,
                "successes": sum(r["status_code"] == 200 for r in rows),
            }
        )
    )
    return (
        0
        if all(r["status_code"] == 200 and r["status"] == "answered" for r in rows)
        and all(
            r["status_code"] == 200 and r["status"] == "search_only"
            for r in search_rows
        )
        and p95 <= 12
        and search_p95 <= 2
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
