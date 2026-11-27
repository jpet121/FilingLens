"""Durable synthesis control and incident evidence boundary."""

from .briefs import fingerprint, replay_identity
from .research import Failure, authorize, sensitive
from .storage import now, uid
from .contracts import instant
from datetime import timedelta
from pathlib import Path
from .storage import sha
import json


def control(tx):
    return tx.get(
        "control",
        "synthesis",
        {
            "version": 0,
            "state": "enabled",
            "reason": None,
            "incident_id": None,
            "changed_at": now(),
            "isolations": [],
        },
    )


def pause(tx, actor_id, body, key):
    authorize(tx, actor_id, ("operator",))
    if sensitive(body.reason):
        raise Failure(422, "SENSITIVE_INPUT_REJECTED", "reason")
    identity = replay_identity(actor_id, "pause", key)
    mark = fingerprint(body.model_dump())
    previous = tx.get("replay", identity)
    state = control(tx)
    if previous:
        if previous["fingerprint"] != mark:
            raise Failure(409, "IDEMPOTENCY_CONFLICT")
        return state
    if state["version"] != body.expected_version:
        raise Failure(409, "STATE_CONFLICT")
    if state["state"] != "incident_stop":
        state.update(state="manual_pause", reason="MANUAL_PAUSE", incident_id=uid())
    state.update(version=state["version"] + 1, changed_at=now())
    from .ledger import append_event

    append_event(tx, {"kind": "incident", "control": state})
    tx.put("control", "synthesis", state)
    tx.put("replay", identity, {"fingerprint": mark})
    tx.audit(actor_id, "synthesis_paused")
    return state


def record_validation(tx, query, result):
    at = query.get("replay_configuration", {}).get("control_clock") or now()
    rejected = result.get("status_reason") == "VALIDATION_FALLBACK"
    events = tx.get("control", "validation_failures", {"events": []})["events"]
    if rejected:
        clock = instant(at)
        events = [
            e
            for e in events
            if clock - timedelta(minutes=10) <= instant(e["at"]) <= clock
        ]
        if query["query_id"] not in {e["query_id"] for e in events}:
            events.append({"query_id": query["query_id"], "at": at})
        tx.audit(
            query["author_id"],
            "validation_rejected",
            "contained",
            trace=query["query_id"],
        )
        if len(events) >= 3:
            state = control(tx)
            state.update(
                state="incident_stop",
                reason="CONTAINED_VALIDATION_FAILURE",
                incident_id=uid(),
                version=state["version"] + 1,
                changed_at=at,
            )
            from .ledger import append_event

            append_event(tx, {"kind": "incident", "control": state})
            tx.put("control", "synthesis", state)
            tx.audit("safety-controller", "incident_stop")
    elif result.get("claims"):
        events = []
    tx.put("control", "validation_failures", {"events": events})


def artifact_hash():
    root = Path(__file__).resolve().parent.parent
    paths = sorted(
        p
        for folder in ["filinglens", "templates", "static"]
        for p in (root / folder).rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    )
    return "sha256:" + sha(
        "".join(
            str(p.relative_to(root)) + ":" + sha(p.read_bytes().hex()) for p in paths
        )
    )


def policy_hash(tx):
    return "sha256:" + sha(json.dumps(tx.list("policy"), sort_keys=True))


def restore(tx, actor_id, body, key):
    authorize(tx, actor_id, ("owner",))
    identity = replay_identity(actor_id, "restore/" + body.incident_id, key)
    mark = fingerprint(body.model_dump())
    state = control(tx)
    replay = tx.get("replay", identity)
    if replay:
        if replay["fingerprint"] != mark:
            raise Failure(409, "IDEMPOTENCY_CONFLICT")
        return state
    incidents = {state["incident_id"]} | {i["incident_id"] for i in state["isolations"]}
    if state["version"] != body.expected_version or body.incident_id not in incidents:
        raise Failure(409, "STATE_CONFLICT")
    references = {
        "reproducer": [body.evidence.reproducer_ref],
        "adjacent_boundary": body.evidence.adjacent_boundary_refs,
        "critical_regression": body.evidence.critical_regression_refs,
        "rights_check": body.evidence.rights_check_refs,
        "restored_behavior": [body.evidence.restored_behavior_ref],
    }
    expected_artifact, expected_policy = artifact_hash(), policy_hash(tx)
    needed = set(p["source_id"] for p in tx.list("policy"))
    for category, identities in references.items():
        for reference in identities:
            receipt = tx.get("proof", reference)
            if not receipt or any(
                receipt.get(k) != v
                for k, v in {
                    "category": category,
                    "incident_id": body.incident_id,
                    "control_version": body.expected_version,
                    "artifact_hash": expected_artifact,
                    "policy_hash": expected_policy,
                    "verdict": "PASS",
                }.items()
            ):
                raise Failure(422, "RESTORATION_EVIDENCE_INVALID")
            if not needed.issubset(set(receipt.get("source_ids", []))):
                raise Failure(422, "RESTORATION_EVIDENCE_INVALID")
            age = (instant(now()) - instant(receipt["checked_at"])).total_seconds()
            if not -300 <= age <= 3600:
                raise Failure(422, "RESTORATION_EVIDENCE_INVALID")
    if any(p.get("isolated") for p in tx.list("policy")):
        raise Failure(422, "RESTORATION_EVIDENCE_INVALID")
    remaining = [i for i in state["isolations"] if i["incident_id"] != body.incident_id]
    state.update(
        state="incident_stop" if remaining else "enabled",
        reason="CRITICAL_EXPOSURE" if remaining else None,
        incident_id=remaining[-1]["incident_id"] if remaining else None,
        isolations=remaining,
        version=state["version"] + 1,
        changed_at=now(),
    )
    from .ledger import append_event

    append_event(tx, {"kind": "incident", "control": state})
    tx.put("control", "synthesis", state)
    tx.put("control", "validation_failures", {"events": []})
    tx.put("replay", identity, {"fingerprint": mark})
    tx.audit(actor_id, "synthesis_restored")
    return state
