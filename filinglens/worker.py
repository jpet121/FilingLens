"""Replay transport worker using the same durable job and pacing boundary."""

from datetime import timedelta

from pydantic import ValidationError

from .contracts import SourceRecord, instant
from .research import Failure, ingest
from .storage import uid
from .storage import now
from .replay_transport import ReplaySource
import os


def enqueue(tx, payload):
    if (
        set(payload) != {"source_id", "responses"}
        or not isinstance(payload["responses"], list)
        or not payload["responses"]
    ):
        raise Failure(422, "VALIDATION_ERROR")
    policy = tx.get("policy", payload["source_id"], {})
    if not policy.get("retain") or not policy.get("index") or policy.get("revoked"):
        raise Failure(403, "FORBIDDEN")
    identity = uid()
    job = {
        "job_id": identity,
        "job_version": 1,
        "source_id": payload["source_id"],
        "status": "queued",
        "next_eligible_at": None,
        "retry_eligible": False,
        "reason": None,
        "attempt": 0,
        "responses": payload["responses"],
    }
    tx.put("job", identity, job)
    tx.audit("local-admin", "job_queued", scope=payload["source_id"])
    return {"job_id": identity, "status": "queued"}


def work(tx, at):
    if not any(j["status"] in ["queued", "transient_wait"] for j in tx.list("job")):
        return {"sent": 0, "mode": "http-replay"}
    with ReplaySource() as transport:
        return process_jobs(tx, at, transport)


def process_jobs(tx, at, transport):
    clock = instant(at)
    sent = 0
    for job in tx.list("job"):
        if job["status"] not in ["queued", "transient_wait"]:
            continue
        if job["next_eligible_at"] and instant(job["next_eligible_at"]) > clock:
            continue
        policy = tx.get("policy", job["source_id"], {})
        if not policy.get("index") or not policy.get("retain") or policy.get("revoked"):
            continue
        sends = [
            r
            for r in tx.list("source_send")
            if r["source_id"] == job["source_id"]
            and clock - timedelta(seconds=1) < instant(r["at"]) <= clock
        ]
        if len(sends) >= 5:
            continue
        send_id = uid()
        identity = (
            "FilingLens/0.1.0 (local HTTP replay; contact: "
            + os.environ.get("FILINGLENS_CONTACT", "local-demo@invalid")
            + ")"
        )
        tx.put(
            "source_send",
            send_id,
            {
                "send_id": send_id,
                "source_id": job["source_id"],
                "job_id": job["job_id"],
                "at": at,
                "actual_send_utc": now(),
                "request_identity": identity,
                "mode": "http-replay",
            },
        )
        sent += 1
        response = job["responses"][min(job["attempt"], len(job["responses"]) - 1)]
        response = transport.fetch(response, identity)
        job["attempt"] += 1
        job["job_version"] += 1
        if response.get("status") in [0, 429, 500, 502, 503, 504]:
            delay = max(
                2 ** min(job["attempt"] - 1, 6), response.get("retry_after_seconds", 0)
            )
            job.update(
                status="transient_wait",
                retry_eligible=True,
                next_eligible_at=(clock + timedelta(seconds=delay))
                .isoformat()
                .replace("+00:00", "Z"),
                reason={
                    "code": "RETRY_LATER",
                    "message": "Temporary source failure; waiting for retry eligibility.",
                },
            )
            tx.put("job", job["job_id"], job)
            tx.audit(
                "ingestion-worker",
                "job_attempt",
                "transient_wait",
                scope=job["source_id"],
            )
            continue
        try:
            if response.get("status") != 200:
                raise Failure(422, "VALIDATION_ERROR")
            record = SourceRecord.model_validate(response["record"])
            if record.source_id != job["source_id"]:
                raise Failure(422, "VALIDATION_ERROR")
            ingest(tx, record)
            job.update(status="completed", retry_eligible=False, next_eligible_at=None)
        except (ValidationError, Failure, KeyError, TypeError):
            job.update(
                status="quarantined",
                retry_eligible=False,
                next_eligible_at=None,
                reason={
                    "code": "INVALID_SOURCE_RECORD",
                    "message": "Permanent source validation failure.",
                },
            )
        tx.put("job", job["job_id"], job)
        tx.audit(
            "ingestion-worker", "job_attempt", job["status"], scope=job["source_id"]
        )
    return {"sent": sent, "mode": "replay"}


def job_view(job):
    return {k: v for k, v in job.items() if k not in ["responses", "attempt"]}
