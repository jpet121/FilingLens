"""Encrypted external control ledger, outside database snapshot contents."""

import hashlib
import json
import os


class LedgerError(Exception):
    pass


def read_events(tx):
    path = tx.home / "external/controls.log"
    if not path.is_file():
        raise LedgerError("External ledger missing")
    events = []
    previous = "0" * 64
    try:
        for index, line in enumerate(path.read_bytes().splitlines(), 1):
            record = json.loads(tx.cipher.decrypt(line))
            if record["sequence"] != index or record["previous_hash"] != previous:
                raise LedgerError("External ledger chain mismatch")
            previous = hashlib.sha256(line).hexdigest()
            record["head_hash"] = previous
            events.append(record)
    except Exception as exc:
        raise LedgerError("External ledger cannot be verified") from exc
    return events


def cursor(events):
    return {
        "sequence": len(events),
        "head_hash": events[-1]["head_hash"] if events else "0" * 64,
    }


def synchronized(tx):
    return tx.get(
        "control", "ledger_cursor", {"sequence": 0, "head_hash": "0" * 64}
    ) == cursor(read_events(tx))


def require_cursor_prefix(events, expected):
    sequence = expected.get("sequence")
    if (
        type(sequence) is not int
        or not 0 <= sequence <= len(events)
        or cursor(events[:sequence]) != expected
    ):
        raise LedgerError("External ledger is older than a committed checkpoint")


def append_event(tx, event):
    # Caller owns the schema-wide PostgreSQL advisory lock. File fsync precedes acknowledgement.
    events = read_events(tx)
    previous = cursor(events)
    if (
        tx.get("control", "ledger_cursor", {"sequence": 0, "head_hash": "0" * 64})
        != previous
    ):
        raise LedgerError("Reconciliation required")
    record = dict(event, sequence=len(events) + 1, previous_hash=previous["head_hash"])
    encoded = tx.cipher.encrypt(json.dumps(record, sort_keys=True).encode())
    with (tx.home / "external/controls.log").open("ab") as handle:
        handle.write(encoded + b"\n")
        handle.flush()
        os.fsync(handle.fileno())
    tx.put(
        "control",
        "ledger_cursor",
        {"sequence": len(events) + 1, "head_hash": hashlib.sha256(encoded).hexdigest()},
    )


def apply_policy(tx, source_id, policy):
    tx.put("policy", source_id, policy)
    from .semantic_search import allows_derived_vectors, purge_source_vectors

    if not allows_derived_vectors(policy):
        purge_source_vectors(tx, source_id)
    for revision in tx.list("revision"):
        affected = any(
            (tx.get("source", identity) or {}).get("source_id") == source_id
            for identity in revision["source_ids"]
        )
        if affected and revision["status"] == "accepted":
            revision["status"] = "superseded"
            tx.put("revision", revision["revision_id"], revision)
            from .briefs import history_event

            history_event(
                tx,
                "policy-controller",
                revision["brief_id"],
                revision["revision_id"],
                "superseded",
                "Current source rights or policy changed.",
            )


def policy_change(tx, payload, actor):
    from .research import Failure

    if set(payload) != {"source_id", "changes"}:
        raise Failure(422, "VALIDATION_ERROR")
    changes = payload["changes"]
    if not changes or any(
        k
        not in [
            "metadata",
            "excerpt",
            "index",
            "retain",
            "model",
            "embed",
            "revoked",
            "isolated",
            "hold",
        ]
        or type(v) is not bool
        for k, v in changes.items()
    ):
        raise Failure(422, "VALIDATION_ERROR")
    old = tx.get("policy", payload["source_id"])
    if not old:
        raise Failure(403, "FORBIDDEN")
    policy = dict(old, **changes, version=old["version"] + 1)
    append_event(
        tx,
        {
            "kind": "policy",
            "source_id": payload["source_id"],
            "policy": policy,
            "actor_id": actor,
        },
    )
    apply_policy(tx, payload["source_id"], policy)
    tx.audit(actor, "policy_changed", scope=payload["source_id"])
    return {
        "source_id": payload["source_id"],
        "version": policy["version"],
        "ledger_verified": True,
    }
