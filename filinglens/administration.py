"""Authenticated local policy execution; no product role or incident simulation controls."""

from datetime import timedelta

from .contracts import instant
from .controls import control
from .ledger import append_event
from .research import Failure, catalog_source
from .storage import now, uid
from .storage import sha
from .contracts import UniverseConfiguration
import json


def redact_question(query):
    query["request"][
        "question"
    ] = "Research question removed under the approved retention procedure."
    for key in ("analysis_question", "understanding", "context"):
        query.pop(key, None)
    query["request"].pop("context_query_id", None)


def cleanup(tx, at, record_event=True):
    clock = instant(at)
    policies = {p["source_id"]: p for p in tx.list("policy")}
    sources = tx.list("source")
    held = {
        s["evidence_id"]
        for s in sources
        if policies.get(s["source_id"], {}).get("hold")
    }
    removed = {
        s["evidence_id"]
        for s in sources
        if not policies.get(s["source_id"], {}).get("retain", False)
        and not policies.get(s["source_id"], {}).get("hold")
    }
    if record_event:
        append_event(tx, {"kind": "cleanup", "at": at})
    restricted = 0
    from .semantic_search import allows_derived_vectors, purge_source_vectors

    for policy in policies.values():
        if not allows_derived_vectors(policy):
            purge_source_vectors(tx, policy["source_id"])
    for source in sources:
        policy = policies.get(source["source_id"], {})
        if policy.get("revoked") or not policy.get("index"):
            tx.connection.execute(
                "DELETE FROM search_index WHERE id=%s", (source["evidence_id"],)
            )
            restricted += 1
        if source["evidence_id"] in removed:
            source["content"] = None
            for key in ["raw_content", "financial", "cell", "curator_claim"]:
                source.pop(key, None)
            tx.put("source", source["evidence_id"], source)
            catalog_source(tx, source)
    protected_briefs = set()
    referenced_queries = set()
    queries = tx.list("query")
    children = {}
    redacted_ids = set()
    for query in queries:
        if set(query["candidate_ids"]) & held:
            continue
        if set(query["candidate_ids"]) & removed:
            redacted_ids.add(query["query_id"])
        children.setdefault(
            (query.get("understanding") or {}).get("context_query_id"), []
        ).append(query["query_id"])
    pending = list(redacted_ids)
    while pending:
        for child in children.get(pending.pop(), []):
            if child not in redacted_ids:
                redacted_ids.add(child)
                pending.append(child)
    for revision in tx.list("revision"):
        referenced_queries.add(revision["snapshot"]["query_id"])
        if set(revision["source_ids"]) & held:
            protected_briefs.add(revision["brief_id"])
        if (
            set(revision["snapshot"]["candidate_ids"]) & removed
            or revision["snapshot"]["query_id"] in redacted_ids
        ) and not set(revision["source_ids"]) & held:
            redact_question(revision["snapshot"])
            tx.put("revision", revision["revision_id"], revision)
    expired = set()
    for query in queries:
        affected = query["query_id"] in redacted_ids
        held_query = bool(set(query["candidate_ids"]) & held)
        if affected and not held_query:
            redact_question(query)
            tx.put("query", query["query_id"], query)
        if (
            not held_query
            and query["query_id"] not in referenced_queries
            and instant(query["created_at"]) < clock - timedelta(days=30)
        ):
            tx.remove("query", query["query_id"])
            expired.add(query["query_id"])
    # Replay receipts remain immutable tombstones: expired queries cannot execute again.
    for event in tx.list("history"):
        if event["brief_id"] not in protected_briefs and removed:
            event["reason"] = None
            tx.put("history", event["event_id"], event)
    for job in tx.list("job"):
        policy = policies.get(job["source_id"], {})
        if not policy.get("retain", False) and not policy.get("hold"):
            job.update(
                responses=[],
                status="quarantined",
                retry_eligible=False,
                reason={
                    "code": "PAYLOAD_REMOVED",
                    "message": "Source payload removed under retention policy.",
                },
            )
            tx.put("job", job["job_id"], job)
    deleted_audits = 0
    for event in tx.list("audit"):
        if (
            not held
            and event["scope"] not in protected_briefs
            and instant(event["at"]) < clock - timedelta(days=90)
        ):
            tx.remove("audit", event["event_id"])
            deleted_audits += 1
    receipt = {
        "held_source_versions": len(held),
        "removed_source_versions": len(removed),
        "restricted_source_versions": restricted,
        "expired_queries": len(expired),
        "expired_audit_events": deleted_audits,
        "policy_mode": "approved local demonstration defaults; firm records schedule remains separate",
    }
    tx.put("control", "retention_receipt", receipt)
    tx.audit("retention-worker", "cleanup_completed")
    return receipt


def record_incident(tx, payload, actor):
    if (
        set(payload) != {"source_ids", "surfaces", "scope_unknown"}
        or type(payload["scope_unknown"]) is not bool
    ):
        raise Failure(422, "VALIDATION_ERROR")
    surfaces = payload["surfaces"]
    if not surfaces or any(
        s not in ["synthesis", "search", "evidence", "brief", "provider"]
        for s in surfaces
    ):
        raise Failure(422, "VALIDATION_ERROR")
    known = {p["source_id"] for p in tx.list("policy")}
    if not set(payload["source_ids"]) <= known:
        raise Failure(422, "VALIDATION_ERROR")
    state = control(tx)
    incident_id = uid()
    at = now()
    scopes = sorted(known if payload["scope_unknown"] else set(payload["source_ids"]))
    isolations = [
        {
            "incident_id": incident_id,
            "surface": surface,
            "source_ids": scopes,
            "scope_unknown": payload["scope_unknown"],
            "changed_at": at,
        }
        for surface in surfaces
    ]
    state.update(
        state="incident_stop",
        reason="CRITICAL_EXPOSURE",
        incident_id=incident_id,
        version=state["version"] + 1,
        changed_at=at,
        isolations=state["isolations"] + isolations,
    )
    append_event(tx, {"kind": "incident", "control": state})
    tx.put("control", "synthesis", state)
    tx.audit(actor, "critical_incident_isolated")
    return state


def remove_account(tx, payload, operator):
    if (
        set(payload) != {"actor_id", "active"}
        or payload["active"] is not False
        or payload["actor_id"] == operator
    ):
        raise Failure(422, "VALIDATION_ERROR")
    actor = tx.get("user", payload["actor_id"])
    if not actor:
        raise Failure(404, "NOT_FOUND")
    append_event(
        tx, {"kind": "account", "actor_id": actor["id"], "changes": {"active": False}}
    )
    actor["active"] = False
    tx.put("user", actor["id"], actor)
    tx.audit(operator, "account_removed")
    return {"actor_id": actor["id"], "active": False}


def apply_universe(tx, payload):
    for issuer in payload["issuers"]:
        tx.put("issuer", issuer["issuer_id"], issuer)
    for alias in payload["aliases"]:
        matching = [
            a
            for a in tx.list("alias")
            if a["issuer_id"] == alias["issuer_id"]
            and a["alias"].casefold() == alias["alias"].casefold()
            and a["effective_from"] == alias["effective_from"]
        ]
        if matching:
            # Keep identical existing aliases stable; changed historical mappings require a new interval.
            continue
        tx.put("alias", "alias-" + sha(json.dumps(alias, sort_keys=True)), alias)
    selected = {item["issuer_id"] for item in payload["issuers"]}
    for actor in tx.list("user"):
        if actor["role"] not in ["analyst", "supervisor"]:
            continue
        actor["issuers"] = payload["grants"].get(
            actor["id"],
            [identity for identity in actor["issuers"] if identity in selected],
        )
        tx.put("user", actor["id"], actor)
    tx.put("control", "universe", {"issuer_ids": sorted(selected)})
    tx.put("control", "data_version", {"version": uid()})


def import_universe(tx, configuration, actor_id):
    payload = configuration.model_dump()
    known = {item["issuer_id"]: item for item in tx.list("issuer")}
    proposed = {item["issuer_id"]: item for item in payload["issuers"]}
    if len(proposed) != len(payload["issuers"]):
        raise Failure(422, "VALIDATION_ERROR")
    for identity, item in proposed.items():
        if identity in known and item != known[identity]:
            raise Failure(409, "STATE_CONFLICT")
    combined = dict(known, **proposed)
    if len({item["cik"] for item in combined.values()}) != len(combined):
        raise Failure(422, "VALIDATION_ERROR")
    aliases = tx.list("alias")
    for item in proposed.values():
        if not any(
            alias["issuer_id"] == item["issuer_id"] and alias["alias"] == item["cik"]
            for alias in aliases + payload["aliases"]
        ):
            raise Failure(422, "VALIDATION_ERROR")
    for alias in payload["aliases"]:
        if alias["issuer_id"] not in combined:
            raise Failure(422, "VALIDATION_ERROR")
        for old in aliases:
            if (old["issuer_id"], old["alias"].casefold()) != (
                alias["issuer_id"],
                alias["alias"].casefold(),
            ):
                continue
            if old == alias:
                continue
            if (
                old["effective_until"] is None
                or instant(alias["effective_from"]) < instant(old["effective_until"])
            ) and (
                alias["effective_until"] is None
                or instant(old["effective_from"]) < instant(alias["effective_until"])
            ):
                raise Failure(409, "STATE_CONFLICT")
        aliases.append(alias)
    for identity, issuers in payload["grants"].items():
        actor = tx.get("user", identity)
        if (
            not actor
            or not actor["active"]
            or actor["role"] not in ["analyst", "supervisor"]
            or len(issuers) > 20
            or len(set(issuers)) != len(issuers)
            or not set(issuers) <= set(proposed)
        ):
            raise Failure(422, "VALIDATION_ERROR")
    append_event(tx, {"kind": "universe", "configuration": payload})
    apply_universe(tx, payload)
    tx.audit(actor_id, "universe_configured")
    return {
        "issuer_count": len(proposed),
        "mode": "approved-local-configuration",
        "updated_actors": sorted(payload["grants"]),
    }
