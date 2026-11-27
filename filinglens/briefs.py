"""Immutable research snapshots with transactional revision state and receipts."""

from copy import deepcopy
import json

from .research import Failure, authorize, grant, project_query, evidence
from .storage import now, sha, uid


def fingerprint(payload):
    return sha(json.dumps(payload, sort_keys=True))


def replay_identity(actor_id, operation, key):
    if not key or len(key) > 128:
        raise Failure(422, "VALIDATION_ERROR", "Idempotency-Key")
    return sha(actor_id + "/" + operation + "/" + key)


def access(tx, actor_id, brief_id, revision_id=None, author_only=False):
    actor = authorize(tx, actor_id)
    brief = tx.get("brief", brief_id)
    if not brief:
        raise Failure(403, "FORBIDDEN")
    revision = tx.get("revision", revision_id or brief["current_revision_id"])
    if not revision or revision["brief_id"] != brief_id:
        raise Failure(403, "FORBIDDEN")
    own = revision["author_id"] == actor_id
    reviewer = (
        not author_only
        and actor["role"] == "supervisor"
        and actor["scope"] == brief["scope"]
        and revision["status"] in ["submitted", "accepted", "returned", "superseded"]
    )
    if not own and not reviewer:
        raise Failure(403, "FORBIDDEN")
    return actor, brief, revision


def validity(tx, actor, revision):
    result = "current"
    for identity in revision["source_ids"]:
        source = tx.get("source", identity)
        if (
            not source
            or not grant(tx, actor, source)
            or not grant(tx, actor, source, "excerpt")
        ):
            return "revoked"
        if source.get("replaced_by"):
            result = "corrected"
    return result


def view(tx, actor, brief, revision):
    query = revision["snapshot"]
    answer = project_query(tx, actor, query)
    current = validity(tx, actor, revision)
    history = sorted(
        [h for h in tx.list("history") if h["brief_id"] == brief["brief_id"]],
        key=lambda h: (h["at"], h["event_id"]),
    )
    history = [
        {
            k: (None if k == "reason" and current == "revoked" else v)
            for k, v in h.items()
            if k != "brief_id"
        }
        for h in history
    ]
    cutoff = answer["cutoff"]
    fields = [
        "status",
        "resolved_issuers",
        "claims",
        "computations",
        "conflicts",
        "gaps",
        "labeled_history",
        "fallback_items",
        "search_results",
        "provenance",
    ]
    if answer["status"] == "search_only":
        answer = dict(
            answer,
            status="abstained",
            claims=[],
            computations=[],
            conflicts=[],
            labeled_history=[],
            fallback_items=[],
            gaps=answer["gaps"]
            + [
                {
                    "kind": "source_unavailable",
                    "message": "Current serving controls require an evidence-only view.",
                    "related_source_ids": [],
                }
            ],
        )
    answer = {k: answer[k] for k in fields}
    answer["source_types"] = query["request"]["source_types"]
    return {
        "brief_id": brief["brief_id"],
        "revision_id": revision["revision_id"],
        "revision": revision["revision"],
        "author_id": revision["author_id"],
        "status": revision["status"],
        "evidence_validity": current,
        "question": (
            "Research question unavailable under current access."
            if current == "revoked"
            else query["request"]["question"]
        ),
        "query_id": query["query_id"],
        "cutoff": cutoff,
        "answer": answer,
        "confirmations": [
            c
            for c in tx.list("confirmation")
            if c["revision_id"] == revision["revision_id"]
        ],
        "notices": (
            []
            if current == "current"
            else [
                {
                    "code": "EVIDENCE_CHANGED",
                    "message": "Evidence changed; refresh research and verify a new revision.",
                }
            ]
        ),
        "history": history,
    }


def history_event(tx, actor_id, brief_id, revision_id, action, reason=None):
    event_id = uid()
    tx.put(
        "history",
        event_id,
        {
            "event_id": event_id,
            "brief_id": brief_id,
            "revision_id": revision_id,
            "at": now(),
            "actor_id": actor_id,
            "action": action,
            "reason": reason,
        },
    )
    tx.audit(actor_id, action, scope=brief_id)


def save(tx, actor_id, query_id, key):
    actor = authorize(tx, actor_id)
    query = tx.get("query", query_id)
    if not query or query["author_id"] != actor_id:
        raise Failure(403, "FORBIDDEN")
    for identity in query["candidate_ids"]:
        if not grant(tx, actor, tx.get("source", identity)):
            raise Failure(403, "FORBIDDEN")
    response = project_query(tx, actor, query)
    if response["status"] not in ["answered", "partial", "abstained"]:
        raise Failure(422, "UNVERIFIED_CLAIMS")
    replay_id = replay_identity(actor_id, "briefs", key)
    existing = tx.get("replay", replay_id)
    mark = fingerprint({"query_id": query_id})
    if existing:
        if existing["fingerprint"] != mark:
            raise Failure(409, "IDEMPOTENCY_CONFLICT")
        a, b, r = access(tx, actor_id, existing["brief_id"], existing["revision_id"])
        if validity(tx, a, r) == "revoked":
            raise Failure(403, "FORBIDDEN")
        return view(tx, a, b, r), 200
    brief_id, revision_id = uid(), uid()
    brief = {
        "brief_id": brief_id,
        "author_id": actor_id,
        "scope": actor["scope"],
        "current_revision_id": revision_id,
        "revision": 1,
    }
    source_ids = sorted(
        {
            identity
            for claim in response.get("claims", [])
            for identity in claim["evidence_ids"]
        }
    )
    revision = {
        "brief_id": brief_id,
        "revision_id": revision_id,
        "revision": 1,
        "author_id": actor_id,
        "status": "draft",
        "snapshot": deepcopy(query),
        "source_ids": source_ids,
        "created_at": now(),
    }
    tx.put("brief", brief_id, brief)
    tx.put("revision", revision_id, revision)
    tx.put(
        "replay",
        replay_id,
        {"fingerprint": mark, "brief_id": brief_id, "revision_id": revision_id},
    )
    history_event(tx, actor_id, brief_id, revision_id, "draft_saved")
    return view(tx, actor, brief, revision), 201


def current_draft(tx, actor_id, brief_id, revision_id):
    actor, brief, revision = access(
        tx, actor_id, brief_id, revision_id, author_only=True
    )
    if brief["current_revision_id"] != revision_id or revision["status"] != "draft":
        raise Failure(409, "REVISION_CONFLICT")
    current = validity(tx, actor, revision)
    if current != "current":
        raise Failure(
            403 if current == "revoked" else 409,
            "FORBIDDEN" if current == "revoked" else "SOURCE_CHANGED",
        )
    return actor, brief, revision


def claim_for(tx, actor, brief, revision, claim_id, evidence_hash):
    projected = view(tx, actor, brief, revision)
    matches = [
        c for c in projected["answer"].get("claims", []) if c["claim_id"] == claim_id
    ]
    if not matches or matches[0]["evidence_hash"] != evidence_hash:
        raise Failure(409, "SOURCE_CHANGED")
    return matches[0]


def inspect(tx, actor_id, brief_id, revision_id, claim_id, body):
    actor, brief, revision = current_draft(tx, actor_id, brief_id, revision_id)
    claim = claim_for(tx, actor, brief, revision, claim_id, body.evidence_hash)
    if body.evidence_id not in claim["evidence_ids"]:
        raise Failure(422, "UNVERIFIED_CLAIMS")
    source = tx.get("source", body.evidence_id)
    projection = evidence(tx, actor, source)
    if projection["display"] != "excerpt":
        raise Failure(403, "FORBIDDEN")
    receipt_id = sha(
        "|".join(
            [
                actor_id,
                brief_id,
                revision_id,
                claim_id,
                body.evidence_hash,
                body.evidence_id,
            ]
        )
    )
    if not tx.get("inspection", receipt_id):
        tx.put(
            "inspection",
            receipt_id,
            {
                "inspection_id": receipt_id,
                "actor_id": actor_id,
                "brief_id": brief_id,
                "revision_id": revision_id,
                "claim_id": claim_id,
                "evidence_hash": body.evidence_hash,
                "evidence_id": body.evidence_id,
                "at": now(),
            },
        )
        tx.audit(actor_id, "evidence_inspected", scope=brief_id)
    return {"evidence": projection, "inspection_id": receipt_id}


def verify(tx, actor_id, brief_id, revision_id, claim_id, body):
    actor, brief, revision = current_draft(tx, actor_id, brief_id, revision_id)
    claim = claim_for(tx, actor, brief, revision, claim_id, body.evidence_hash)
    inspected = set()
    for identity in body.inspection_ids:
        receipt = tx.get("inspection", identity)
        if not receipt or any(
            receipt[k] != v
            for k, v in {
                "actor_id": actor_id,
                "brief_id": brief_id,
                "revision_id": revision_id,
                "claim_id": claim_id,
                "evidence_hash": body.evidence_hash,
            }.items()
        ):
            raise Failure(422, "UNVERIFIED_CLAIMS")
        inspected.add(receipt["evidence_id"])
    if inspected != set(claim["evidence_ids"]):
        raise Failure(422, "UNVERIFIED_CLAIMS")
    identity = sha(
        "|".join([actor_id, brief_id, revision_id, claim_id, body.evidence_hash])
    )
    if not tx.get("confirmation", identity):
        tx.put(
            "confirmation",
            identity,
            {
                "claim_id": claim_id,
                "evidence_hash": body.evidence_hash,
                "actor_id": actor_id,
                "revision_id": revision_id,
                "verified_at": now(),
            },
        )
        tx.audit(actor_id, "claim_confirmed", scope=brief_id)
    return view(tx, actor, brief, revision)


def submit(tx, actor_id, brief_id, body, key):
    actor, brief, revision = access(
        tx, actor_id, brief_id, body.expected_revision_id, author_only=True
    )
    current = validity(tx, actor, revision)
    if current != "current":
        raise Failure(
            403 if current == "revoked" else 409,
            "FORBIDDEN" if current == "revoked" else "SOURCE_CHANGED",
        )
    identity = replay_identity(actor_id, "briefs/" + brief_id + "/submit", key)
    mark = fingerprint(body.model_dump())
    replay = tx.get("replay", identity)
    if replay:
        if replay["fingerprint"] != mark:
            raise Failure(409, "IDEMPOTENCY_CONFLICT")
        return view(tx, actor, brief, revision)
    if (brief["current_revision_id"], revision["revision"], revision["status"]) != (
        body.expected_revision_id,
        body.expected_revision,
        body.expected_state,
    ) or revision["status"] != "draft":
        raise Failure(409, "REVISION_CONFLICT")
    result = view(tx, actor, brief, revision)
    claims = result["answer"].get("claims", [])
    confirmations = {
        (c["claim_id"], c["evidence_hash"], c["actor_id"])
        for c in result["confirmations"]
    }
    if not claims or any(
        (c["claim_id"], c["evidence_hash"], actor_id) not in confirmations
        for c in claims
    ):
        raise Failure(422, "UNVERIFIED_CLAIMS")
    revision["status"] = "submitted"
    tx.put("revision", revision["revision_id"], revision)
    tx.put(
        "replay",
        identity,
        {"fingerprint": mark, "revision_id": revision["revision_id"]},
    )
    history_event(tx, actor_id, brief_id, revision["revision_id"], "submitted")
    return view(tx, actor, brief, revision)


def review(tx, actor_id, brief_id, body, key):
    actor, brief, revision = access(tx, actor_id, brief_id, body.expected_revision_id)
    if (
        actor["role"] != "supervisor"
        or actor_id == revision["author_id"]
        or actor["scope"] != brief["scope"]
    ):
        raise Failure(403, "FORBIDDEN")
    if validity(tx, actor, revision) != "current":
        raise Failure(409, "SOURCE_CHANGED")
    identity = replay_identity(actor_id, "briefs/" + brief_id + "/review", key)
    mark = fingerprint(body.model_dump())
    replay = tx.get("replay", identity)
    if replay:
        if replay["fingerprint"] != mark:
            raise Failure(409, "IDEMPOTENCY_CONFLICT")
        return view(tx, actor, brief, revision)
    if (brief["current_revision_id"], revision["revision"], revision["status"]) != (
        body.expected_revision_id,
        body.expected_revision,
        body.expected_state,
    ) or revision["status"] != "submitted":
        raise Failure(409, "REVISION_CONFLICT")
    if body.decision == "returned" and (not body.reason or not body.reason.strip()):
        raise Failure(422, "VALIDATION_ERROR", "reason")
    if body.reason:
        from .research import sensitive

        if sensitive(body.reason):
            raise Failure(422, "SENSITIVE_INPUT_REJECTED", "reason")
    result = view(tx, actor, brief, revision)
    confirmations = {
        (c["claim_id"], c["evidence_hash"], c["actor_id"])
        for c in result["confirmations"]
    }
    if any(
        (c["claim_id"], c["evidence_hash"], revision["author_id"]) not in confirmations
        for c in result["answer"].get("claims", [])
    ):
        raise Failure(422, "UNVERIFIED_CLAIMS")
    if tx.get("decision", revision["revision_id"]):
        raise Failure(409, "STATE_CONFLICT")
    revision["status"] = body.decision
    tx.put("revision", revision["revision_id"], revision)
    tx.put(
        "decision",
        revision["revision_id"],
        {"reviewer_id": actor_id, "decision": body.decision, "at": now()},
    )
    tx.put(
        "replay",
        identity,
        {"fingerprint": mark, "revision_id": revision["revision_id"]},
    )
    history_event(
        tx, actor_id, brief_id, revision["revision_id"], body.decision, body.reason
    )
    return view(tx, actor, brief, revision)


def revise(tx, actor_id, brief_id, body, key):
    actor, brief, prior = access(
        tx, actor_id, brief_id, body.expected_revision_id, author_only=True
    )
    identity = replay_identity(actor_id, "briefs/" + brief_id + "/revisions", key)
    mark = fingerprint(body.model_dump())
    replay = tx.get("replay", identity)
    if replay:
        if replay["fingerprint"] != mark:
            raise Failure(409, "IDEMPOTENCY_CONFLICT")
        revision = tx.get("revision", replay["revision_id"])
        if validity(tx, actor, revision) == "revoked":
            raise Failure(403, "FORBIDDEN")
        return view(tx, actor, brief, revision), 200
    if (brief["current_revision_id"], prior["revision"], prior["status"]) != (
        body.expected_revision_id,
        body.expected_revision,
        body.expected_state,
    ):
        raise Failure(409, "REVISION_CONFLICT")
    if prior["status"] == "submitted":
        raise Failure(409, "STATE_CONFLICT")
    if body.query_id:
        query = tx.get("query", body.query_id)
        if not query or query["author_id"] != actor_id:
            raise Failure(403, "FORBIDDEN")
    elif prior["status"] == "returned" and validity(tx, actor, prior) == "current":
        query = prior["snapshot"]
    else:
        raise Failure(422, "VALIDATION_ERROR", "query_id")
    answer = project_query(tx, actor, query)
    if answer["status"] not in ["answered", "partial", "abstained"]:
        raise Failure(422, "UNVERIFIED_CLAIMS")
    source_ids = sorted(
        {i for c in answer.get("claims", []) for i in c["evidence_ids"]}
    )
    revision = {
        "brief_id": brief_id,
        "revision_id": uid(),
        "revision": prior["revision"] + 1,
        "author_id": actor_id,
        "status": "draft",
        "snapshot": deepcopy(query),
        "source_ids": source_ids,
        "created_at": now(),
    }
    if prior["status"] == "accepted":
        prior["status"] = "superseded"
        tx.put("revision", prior["revision_id"], prior)
        history_event(
            tx,
            actor_id,
            brief_id,
            prior["revision_id"],
            "superseded",
            "A new revision was created.",
        )
    brief.update(
        current_revision_id=revision["revision_id"], revision=revision["revision"]
    )
    tx.put("brief", brief_id, brief)
    tx.put("revision", revision["revision_id"], revision)
    tx.put(
        "replay",
        identity,
        {"fingerprint": mark, "revision_id": revision["revision_id"]},
    )
    history_event(tx, actor_id, brief_id, revision["revision_id"], "revised")
    return view(tx, actor, brief, revision), 201


def correction_options(tx, actor_id, brief_id, revision_id, claim_id):
    actor, brief, revision = current_draft(tx, actor_id, brief_id, revision_id)
    projected = view(tx, actor, brief, revision)
    if claim_id not in {c["claim_id"] for c in projected["answer"].get("claims", [])}:
        raise Failure(409, "SOURCE_CHANGED")
    from .research import current_sources
    from .claims import support_record, inference_record, render_claim

    selected, _, _ = current_sources(
        tx,
        actor,
        revision["snapshot"]["request"],
        revision["snapshot"]["candidate_ids"],
    )
    items = []
    for source in selected:
        if not grant(tx, actor, source, "excerpt"):
            continue
        issuer_name = tx.get("issuer", source["issuer_id"])["legal_name"]
        for record in [
            support_record(source, issuer_name),
            inference_record(source, issuer_name),
        ]:
            if record:
                items.append(render_claim(record, source))
    return {"items": items}


def correct(tx, actor_id, brief_id, body, key):
    actor, brief, prior = access(
        tx, actor_id, brief_id, body.expected_revision_id, author_only=True
    )
    identity = replay_identity(actor_id, "briefs/" + brief_id + "/correct", key)
    mark = fingerprint(body.model_dump())
    previous = tx.get("replay", identity)
    if previous:
        if previous["fingerprint"] != mark:
            raise Failure(409, "IDEMPOTENCY_CONFLICT")
        revision = tx.get("revision", previous["revision_id"])
        if validity(tx, actor, revision) == "revoked":
            raise Failure(403, "FORBIDDEN")
        return view(tx, actor, brief, revision), 200
    options = correction_options(
        tx, actor_id, brief_id, body.expected_revision_id, body.claim_id
    )["items"]
    replacement = next(
        (
            c
            for c in options
            if c["support_record_id"] == body.replacement_support_record_id
        ),
        None,
    )
    if not replacement:
        raise Failure(422, "UNVERIFIED_CLAIMS")
    prior_claims = view(tx, actor, brief, prior)["answer"].get("claims", [])
    selection = {
        c["support_record_id"] for c in prior_claims if c["claim_id"] != body.claim_id
    }
    selection.add(replacement["support_record_id"])
    if replacement.get("premise_claim_ids") and any(
        p.replace("claim-", "", 1) not in selection
        for p in replacement["premise_claim_ids"]
    ):
        raise Failure(422, "UNVERIFIED_CLAIMS")
    query = deepcopy(prior["snapshot"])
    query.update(query_id=uid(), selected_support_records=sorted(selection))
    tx.put("query", query["query_id"], query)
    from .contracts import RevisionRequest

    revision_body = RevisionRequest(
        expected_revision_id=body.expected_revision_id,
        expected_revision=body.expected_revision,
        expected_state=body.expected_state,
        query_id=query["query_id"],
    )
    result, status = revise(
        tx, actor_id, brief_id, revision_body, "correction-" + sha(key)
    )
    tx.put(
        "replay", identity, {"fingerprint": mark, "revision_id": result["revision_id"]}
    )
    return result, status
