"""Encrypted consistent snapshots; serving stays fenced until external controls replay."""

from datetime import datetime, timezone
from decimal import Decimal, localcontext
import json
import time

from .contracts import instant
from .ledger import (
    read_events,
    cursor,
    apply_policy,
    LedgerError,
    require_cursor_prefix,
)
from .research import Failure
from .storage import now


def backup(tx, path, schema):
    records = tx.connection.execute(
        "SELECT kind,id,data FROM records ORDER BY kind,id"
    ).fetchall()
    index = tx.connection.execute(
        "SELECT id,terms::text FROM search_index ORDER BY id"
    ).fetchall()
    snapshot = {
        "format": "filinglens-snapshot-v1",
        "schema": schema,
        "created_at": now(),
        "records": [[k, i, bytes(d).hex()] for k, i, d in records],
        "search": index,
    }
    encoded = tx.cipher.encrypt(json.dumps(snapshot).encode())
    with path.open("xb") as handle:
        handle.write(encoded)
    tx.audit("recovery-operator", "backup_completed")
    return {
        "created_at": snapshot["created_at"],
        "encrypted": True,
        "records": len(records),
    }


def replay_controls(tx):
    events = read_events(tx)
    for event in events:
        if event["kind"] == "policy":
            apply_policy(tx, event["source_id"], event["policy"])
        elif event["kind"] == "charge":
            tx.put("attempt", event["attempt"]["attempt_id"], event["attempt"])
        elif event["kind"] == "account":
            actor = tx.get("user", event["actor_id"])
            if not actor and event.get("create"):
                actor = dict(event["changes"])
            if actor:
                actor.update(event["changes"])
                tx.put("user", actor["id"], actor)
        elif event["kind"] == "universe":
            from .administration import apply_universe

            apply_universe(tx, event["configuration"])
        elif event["kind"] == "incident":
            tx.put("control", "synthesis", event["control"])
        elif event["kind"] == "source_change":
            from .research import catalog_source, invalidate_acceptance, apply_successor

            metadata = event["new_metadata"]
            affected = apply_successor(tx, event["prior_id"], metadata)
            if not tx.get("source", metadata["evidence_id"]):
                tx.put("source", metadata["evidence_id"], metadata)
                catalog_source(tx, metadata)
            invalidate_acceptance(
                tx, affected, "A post-backup source change requires refreshed evidence."
            )
        elif event["kind"] == "cleanup":
            from .administration import cleanup

            cleanup(tx, event["at"], record_event=False)
        else:
            raise LedgerError("Unknown control event")
    tx.put("control", "ledger_cursor", cursor(events))
    from .runner import budget, money_text

    current = budget(tx)
    attempts = [a for a in tx.list("attempt") if a.get("period") == current["period"]]
    if any(a["status"] == "reserved" for a in attempts):
        raise LedgerError("Attempt charge requires reconciliation")
    with localcontext() as context:
        context.prec = 128
        current["settled_usd"] = money_text(
            sum((Decimal(a["actual_usd"]) for a in attempts), Decimal("0"))
        )
    current["reserved_usd"] = "0.00"
    tx.put("budget", "monthly", current)
    return len(events)


def restore(store, path, actor_id):
    started = time.monotonic()
    flag = store.config.home / "maintenance.flag"
    flag.write_text("Recovery in progress; serving fenced.")
    with store.transaction() as tx:
        snapshot = json.loads(tx.cipher.decrypt(path.read_bytes()))
        if (
            snapshot["format"] != "filinglens-snapshot-v1"
            or snapshot["schema"] != store.config.schema
        ):
            raise Failure(422, "VALIDATION_ERROR")
        loss = (
            datetime.now(timezone.utc) - instant(snapshot["created_at"])
        ).total_seconds()
        if not 0 <= loss <= 86400:
            raise Failure(422, "RESTORATION_EVIDENCE_INVALID")
        # Decode and validate all records before replacing this application schema's contents.
        events = read_events(tx)
        empty_cursor = {"sequence": 0, "head_hash": "0" * 64}
        require_cursor_prefix(events, tx.get("control", "ledger_cursor", empty_cursor))
        snapshot_cursor = empty_cursor
        records = []
        for kind, identity, encoded in snapshot["records"]:
            data = bytes.fromhex(encoded)
            decoded = json.loads(tx.cipher.decrypt(data))
            if (kind, identity) == ("control", "ledger_cursor"):
                snapshot_cursor = decoded
            records.append((kind, identity, data))
        require_cursor_prefix(events, snapshot_cursor)
        tx.connection.execute("DELETE FROM records")
        tx.connection.execute("DELETE FROM search_index")
        tx.connection.execute("DELETE FROM source_catalog")
        with tx.connection.cursor() as db:
            db.executemany(
                "INSERT INTO records(kind,id,data) VALUES (%s,%s,%s)", records
            )
            db.executemany(
                "INSERT INTO search_index(id,terms) VALUES (%s,%s::tsvector)",
                snapshot["search"],
            )
        tx.put("control", "recovery", {"state": "replaying_controls"})
        from .deployment import Deployment
        if Deployment.environment().production:
            # Restoring a snapshot must not revive signed-out sessions or consumed OIDC callbacks.
            tx.connection.execute("DELETE FROM records WHERE kind IN ('session','oidc_state')")
        from .research import catalog_source

        for source in tx.list("source"):
            catalog_source(tx, source)
        count = replay_controls(tx)
        tx.put("control", "recovery", {"state": "verifying"})
        for source in tx.list("source"):
            if source["content"] is not None and not source.get("parent_id"):
                from .storage import sha

                if source["digest"] != "sha256:" + sha(
                    source.get("raw_content", source["content"])
                ):
                    raise LedgerError("Source integrity failed")
        elapsed = time.monotonic() - started
        if elapsed > 14400:
            raise Failure(503, "UNAVAILABLE")
        receipt = {
            "state": "ready",
            "checkpoint_at": snapshot["created_at"],
            "elapsed_seconds": str(elapsed),
            "loss_window_seconds": str(loss),
            "replayed_events": count,
            "proof_refs": [],
            "notice": {
                "code": "LOCAL_RESTORE_VERIFIED",
                "message": "Local snapshot and external controls reconciled.",
            },
        }
        tx.put("control", "recovery", receipt)
        tx.audit(actor_id, "restore_completed")
    flag.unlink()
    return receipt
