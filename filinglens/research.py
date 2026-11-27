"""Authorized ingestion, historical selection and evidence projection."""

from datetime import datetime, timezone
import hashlib
import hmac
import json
import re
from typing import Any
from decimal import Decimal

from .contracts import QueryRequest, SourceRecord, instant
from .storage import now, sha, uid
from .semantic_search import has_strict_constraints, strict_match


class Failure(Exception):
    def __init__(self, status, code, field=None):
        self.status, self.code, self.field = status, code, field


def authorize(tx, actor_id, roles=("analyst", "supervisor")):
    actor = tx.get("user", actor_id)
    if not actor or not actor["active"] or actor["role"] not in roles:
        raise Failure(403, "FORBIDDEN")
    from .ledger import synchronized, LedgerError

    try:
        if not synchronized(tx) or (tx.home / "maintenance.flag").exists():
            raise Failure(503, "UNAVAILABLE")
    except LedgerError:
        raise Failure(503, "UNAVAILABLE") from None
    if tx.get("control", "recovery", {"state": "ready"})["state"] != "ready":
        raise Failure(503, "UNAVAILABLE")
    return actor


def grant(tx, actor, source, use="metadata"):
    policy = tx.get("policy", source["source_id"], {})
    return (
        source["issuer_id"] in actor["issuers"]
        and policy.get(use, False)
        and serving_use_allowed(tx, source["source_id"], use)
        and not policy.get("revoked", False)
        and not policy.get("isolated", False)
    )


def serving_use_allowed(tx, source_id, use):
    state = tx.get("control", "synthesis", {"isolations": []})
    for isolation in state["isolations"]:
        if not isolation["scope_unknown"] and source_id not in isolation["source_ids"]:
            continue
        if (
            isolation["surface"] in ["search", "evidence", "brief"]
            or isolation["surface"] == "provider"
            and use in ["model", "embed"]
        ):
            return False
    return True


def tokenize(value):
    return [
        w
        for w in re.findall(r"[a-z0-9]+", value.lower())
        if len(w) > 2
        and w
        not in {
            "what",
            "the",
            "and",
            "for",
            "did",
            "with",
            "its",
            "are",
            "was",
            "has",
            "about",
            "how",
            "from",
            "could",
        }
    ]


def terms(tx, value):
    # HMAC token index avoids persisting readable source lexemes beside encrypted bytes.
    key = tx.cipher._signing_key
    return sorted(
        {
            hmac.new(key, word.encode(), hashlib.sha256).hexdigest()
            for word in tokenize(value)
        }
    )


def is_change_overview(question):
    words = set(re.findall(r"[a-z0-9]+", question.casefold()))
    changes = {
        "change",
        "changed",
        "changes",
        "new",
        "latest",
        "recent",
        "update",
        "updates",
        "happened",
    }
    framing = {
        "what",
        "whats",
        "s",
        "has",
        "have",
        "is",
        "are",
        "the",
        "any",
        "been",
        "tell",
        "me",
        "show",
        "please",
        "for",
        "this",
        "issuer",
        "company",
    }
    return bool(words & changes) and words <= changes | framing


def catalog_source(tx, source):
    tx.connection.execute(
        """INSERT INTO source_catalog(id,issuer_id,source_id,source_type,available_at,
        public_at,successor_at,has_content,digest,parent_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT(id) DO UPDATE SET successor_at=excluded.successor_at,has_content=excluded.has_content,
        digest=excluded.digest,available_at=excluded.available_at""",
        (
            source["evidence_id"],
            source["issuer_id"],
            source["source_id"],
            source["source_type"],
            source["verified_available_at"],
            source["publication_or_acceptance_at"],
            source["successor_at"],
            source["content"] is not None,
            source["digest"],
            source.get("parent_id"),
        ),
    )


def eligible_catalog(tx, actor, request, kind="current", subset=None, limit=None):
    sources = [
        p["source_id"]
        for p in tx.list("policy")
        if p.get("metadata")
        and p.get("index")
        and not p.get("revoked")
        and not p.get("isolated")
        and serving_use_allowed(tx, p["source_id"], "index")
    ]
    issuers = [i for i in request["issuer_ids"] if i in actor["issuers"]]
    clauses = ["issuer_id=ANY(%s)", "source_type=ANY(%s)", "source_id=ANY(%s)"]
    params = [issuers, list(allowed_types(request["source_types"])), sources]
    cutoff = request["as_of_utc"]
    if kind == "unknown":
        clauses += ["available_at IS NULL"]
    else:
        clauses += ["available_at<=%s::timestamptz", "public_at<=%s::timestamptz"]
        params.extend([cutoff, cutoff])
        if kind == "history":
            clauses += ["successor_at<=%s::timestamptz"]
        else:
            clauses += ["(successor_at IS NULL OR successor_at>%s::timestamptz)"]
        params.append(cutoff)
    if subset is not None:
        clauses += ["id=ANY(%s)"]
        params.append(subset)
    if kind == "missing":
        clauses += ["NOT has_content"]
    query = (
        "SELECT id,digest,has_content FROM source_catalog WHERE "
        + " AND ".join(clauses)
        + " ORDER BY id"
    )
    if limit is not None:
        query += " LIMIT %s"
        params.append(limit)
    return tx.connection.execute(query, params).fetchall()


def sensitive(value):
    return bool(
        re.search(
            r"\b(customer|client|account|ssn|social security|my address|my phone)\b|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|\b\d{3}[- ]\d{2}[- ]\d{4}\b",
            value,
            re.I,
        )
    )


def ingest(tx, record: SourceRecord):
    source = record.model_dump()
    if not tx.get("issuer", source["issuer_id"]) or (source["source_id"] == "news") != (
        source["source_type"] == "news"
    ):
        raise Failure(422, "VALIDATION_ERROR", "issuer_id")
    policy = tx.get("policy", source["source_id"], {})
    if not policy.get("index") or not policy.get("retain") or policy.get("revoked"):
        raise Failure(403, "FORBIDDEN")
    if source["source_type"] != "news" and not re.fullmatch(
        r"\d{10}-\d{2}-\d{6}", source["item_id"]
    ):
        raise Failure(422, "VALIDATION_ERROR", "item_id")
    existing = tx.get("source", source["evidence_id"])
    fingerprint = sha(json.dumps(source, sort_keys=True))
    if existing:
        if existing["fingerprint"] != fingerprint:
            raise Failure(409, "SOURCE_CHANGED")
        if existing["content"] is not None or source["content"] is None:
            return existing
        if existing["digest"] != "sha256:" + sha(source["content"]):
            raise Failure(409, "SOURCE_CHANGED")
    if source["proof_kind"] == "immutable_capture":
        source["verified_available_at"] = source["observed_at"]
    if source["proof_kind"] == "unverified":
        source["verified_available_at"] = None
    source.update(
        ingested_at=now(),
        digest="sha256:" + sha(source["content"] or ""),
        fingerprint=fingerprint,
        successor_at=None,
        replaced_by=None,
    )
    if (
        source["content"]
        and "<table" in source["content"].lower()
        and source["source_type"] != "news"
    ):
        from .financial import parse_financial, TableReader

        source["financial"] = parse_financial(source["content"].encode())
        if source["financial"]["gap"] is None:
            mapping = {
                c["cell_id"]: "cell-" + sha(source["evidence_id"] + c["cell_id"])[:24]
                for c in source["financial"]["cells"]
            }
            for cell in source["financial"]["cells"]:
                cell["cell_id"] = mapping[cell["cell_id"]]
            for operand in ["current", "prior"]:
                value = source["financial"]["calculation"][operand]
                value["cell_id"] = mapping[value["cell_id"]]
        source["raw_content"] = source["content"]
        reader = TableReader()
        reader.feed(source["raw_content"])
        source["content"] = " ".join(" ".join(reader.text).split())
    if source["replaces"]:
        prior = tx.get("source", source["replaces"])
        if not prior or (prior["logical_id"], prior["section"], prior["issuer_id"]) != (
            source["logical_id"],
            source["section"],
            source["issuer_id"],
        ):
            raise Failure(422, "VALIDATION_ERROR", "replaces")
        affected = apply_successor(tx, prior["evidence_id"], source)
        from .ledger import append_event

        safe_metadata = {
            k: v
            for k, v in source.items()
            if k not in ["content", "raw_content", "financial", "curator_claim"]
        }
        safe_metadata["content"] = None
        append_event(
            tx,
            {
                "kind": "source_change",
                "prior_id": prior["evidence_id"],
                "new_metadata": safe_metadata,
            },
        )
        invalidate_acceptance(tx, affected, "Cited evidence was corrected.")
    tx.put("source", source["evidence_id"], source)
    catalog_source(tx, source)
    if source.get("financial") and source["financial"]["gap"] is None:
        for cell in source["financial"]["cells"]:
            child = dict(
                source,
                evidence_id=cell["cell_id"],
                parent_id=source["evidence_id"],
                cell=cell,
                content=cell["original_text"],
                locator=cell["table"]
                + " / Revenue / "
                + " / ".join(cell["header_path"]),
            )
            child.pop("financial", None)
            child.pop("raw_content", None)
            tx.put("source", child["evidence_id"], child)
            catalog_source(tx, child)
            tx.connection.execute(
                "INSERT INTO search_index(id,terms) VALUES (%s,to_tsvector('simple',%s))",
                (child["evidence_id"], " ".join(terms(tx, child["locator"]))),
            )
    hashed = " ".join(terms(tx, (source["content"] or "") + " " + source["locator"]))
    tx.connection.execute(
        "INSERT INTO search_index(id,terms) VALUES (%s,to_tsvector('simple',%s))",
        (source["evidence_id"], hashed),
    )
    tx.put(
        "checkpoint",
        source["source_id"],
        {"source_id": source["source_id"], "at": now()},
    )
    tx.put("control", "data_version", {"version": uid()})
    tx.audit(
        "ingestion-worker",
        "ingested",
        scope=source["source_id"],
        trace=source["evidence_id"],
    )
    return source


def apply_successor(tx, prior_id, successor):
    affected = {prior_id}
    children = [
        row[0]
        for row in tx.connection.execute(
            "SELECT id FROM source_catalog WHERE parent_id=%s", (prior_id,)
        ).fetchall()
    ]
    for identity in [prior_id, *children]:
        prior = tx.get("source", identity)
        if prior:
            prior.update(
                successor_at=successor["verified_available_at"],
                replaced_by=successor["evidence_id"],
            )
            tx.put("source", identity, prior)
            catalog_source(tx, prior)
            affected.add(identity)
    tx.put("control", "data_version", {"version": uid()})
    return affected


def invalidate_acceptance(tx, identities, reason):
    for revision in tx.list("revision"):
        if (
            revision["status"] == "accepted"
            and set(revision["source_ids"]) & identities
        ):
            revision["status"] = "superseded"
            tx.put("revision", revision["revision_id"], revision)
            from .briefs import history_event

            history_event(
                tx,
                "source-controller",
                revision["brief_id"],
                revision["revision_id"],
                "superseded",
                reason,
            )


def evidence(tx, actor, source):
    if not grant(tx, actor, source):
        raise Failure(403, "FORBIDDEN")
    metadata = {
        key: source[key]
        for key in [
            "evidence_id",
            "issuer_id",
            "source_type",
            "publisher_or_form",
            "item_id",
            "locator",
            "revision_label",
            "publication_or_acceptance_at",
            "verified_available_at",
            "observed_at",
            "ingested_at",
        ]
    }
    metadata.update(
        evidence_kind="cell" if "cell" in source else "passage",
        source_version_id=source.get("parent_id", source["evidence_id"]),
        original_state="withheld",
    )
    url = source.get("original_url")
    if url and re.match(r"^https://(?:www\.)?sec\.gov/", url):
        metadata.update(original_state="available", original_url=url)
    if source["content"] is None:
        metadata["original_state"] = "unavailable"
        metadata.pop("original_url", None)
    if not grant(tx, actor, source, "excerpt") or source["content"] is None:
        return {"display": "metadata_only", "metadata": metadata}
    projection = {
        "display": "excerpt",
        "metadata": metadata,
        "before": "",
        "excerpt": source["content"],
        "after": "",
    }
    if "cell" in source:
        projection["cell"] = {k: v for k, v in source["cell"].items() if k != "amount"}
    return projection


def allowed_types(types):
    return set(types) | {
        t + "/A" for t in types if t != "news" and not t.endswith("/A")
    }


def current_sources(tx, actor, request, subset=None):
    current, history, gaps = [], [], []
    if subset is not None:
        for identity, _, _ in eligible_catalog(tx, actor, request, "missing", limit=12):
            gaps.append(
                {
                    "kind": "missing_version_interval",
                    "message": "Original version bytes are unavailable.",
                    "related_source_ids": [identity],
                }
            )
    for identity, _, _ in eligible_catalog(tx, actor, request, "unknown", limit=12):
        source = tx.get("source", identity)
        if grant(tx, actor, source):
            gaps.append(
                {
                    "kind": "unverified_availability",
                    "message": "Availability is unverified.",
                    "related_source_ids": [source["evidence_id"]],
                }
            )
    for kind, target in [("current", current), ("history", history)]:
        for identity, _, has_content in eligible_catalog(
            tx,
            actor,
            request,
            kind,
            subset=subset if kind == "current" else None,
            limit=12 if kind == "history" else None,
        ):
            source = tx.get("source", identity)
            if not grant(tx, actor, source):
                continue
            if not has_content:
                gaps.append(
                    {
                        "kind": "missing_version_interval",
                        "message": "Original version bytes are unavailable.",
                        "related_source_ids": [identity],
                    }
                )
            else:
                target.append(source)
    return current, history, gaps


def coverage(tx, actor, request, at=None):
    sources = []
    selected = allowed_types(request["source_types"])
    for identity, kind in [("edgar", "8-K"), ("news", "news")]:
        if (identity == "news") != ("news" in selected) and identity == "news":
            continue
        if identity == "edgar" and not any(t != "news" for t in selected):
            continue
        policy = tx.get("policy", identity, {})
        visible = (
            policy.get("metadata")
            and not policy.get("revoked")
            and not policy.get("isolated")
        )
        rows = (
            tx.connection.execute(
                """SELECT count(*),max(available_at) FROM source_catalog
            WHERE source_id=%s AND issuer_id=ANY(%s) AND source_type=ANY(%s)""",
                (
                    identity,
                    [i for i in request["issuer_ids"] if i in actor["issuers"]],
                    list(selected),
                ),
            ).fetchone()
            if visible
            else (0, None)
        )
        count, stamp = rows
        mode = "synthetic" if identity == "news" else "recorded"
        if count:
            latest_row = tx.connection.execute(
                """SELECT id FROM source_catalog WHERE source_id=%s
                AND issuer_id=ANY(%s) AND source_type=ANY(%s) AND available_at IS NOT NULL
                AND parent_id IS NULL ORDER BY available_at DESC,id LIMIT 1""",
                (
                    identity,
                    [i for i in request["issuer_ids"] if i in actor["issuers"]],
                    list(selected),
                ),
            ).fetchone()
            if latest_row:
                mode = tx.get("source", latest_row[0])["mode"]
        latest = stamp.isoformat().replace("+00:00", "Z") if stamp else None
        lag = (
            None
            if latest is None
            else max(0, (instant(at or now()) - instant(latest)).total_seconds() / 60)
        )
        health = (
            "unavailable"
            if not count
            else (
                "isolated"
                if policy.get("isolated")
                else "degraded" if lag is not None and lag > 60 else "healthy"
            )
        )
        sources.append(
            {
                "source_id": identity,
                "source_type": kind,
                "mode": mode,
                "health": health,
                "lag_minutes": None if lag is None else format(Decimal(str(lag)), "f"),
                "data_as_of_utc": latest,
            }
        )
    degraded = any(s["health"] != "healthy" for s in sources)
    return {
        "sources": sources,
        "active_degradation": degraded,
        "degradation_notices": (
            [
                {
                    "code": "COVERAGE_INCOMPLETE",
                    "message": "Requested source coverage is incomplete or stale.",
                }
            ]
            if degraded
            else []
        ),
    }


def project_query(tx, actor, query):
    request = query["request"]
    if any(i not in actor["issuers"] for i in request["issuer_ids"]):
        raise Failure(403, "FORBIDDEN")
    if query.get("clarification"):
        return dict(
            query["clarification"],
            query_id=query["query_id"],
            status="clarify",
            cutoff={
                "resolved_utc": request["as_of_utc"],
                "display_timezone": request["display_timezone"],
            },
            understanding=query["understanding"],
        )
    selected, history, gaps = current_sources(
        tx, actor, request, query["candidate_ids"]
    )
    by_id = {s["evidence_id"]: s for s in selected}
    selected = [by_id[i] for i in query["candidate_ids"] if i in by_id]
    ranked = [
        {"rank": n, "evidence": evidence(tx, actor, s)}
        for n, s in enumerate(selected[:12], 1)
    ]
    result = {
        "query_id": query["query_id"],
        "status": "search_only",
        "status_reason": "SYNTHESIS_DISABLED",
        "resolved_issuers": [tx.get("issuer", i) for i in request["issuer_ids"]],
        "cutoff": {
            "resolved_utc": request["as_of_utc"],
            "display_timezone": request["display_timezone"],
        },
        "coverage": coverage(
            tx,
            actor,
            request,
            query.get("replay_configuration", {}).get("coverage_clock"),
        ),
        "provenance": {
            "trace_id": query["query_id"],
            "corpus_manifest_hash": query["corpus_hash"],
            "retrieval_config_version": query.get(
                "retrieval_config_version", "keyword-hmac-v1"
            ),
            "model_version": None,
        },
        "search_results": ranked,
        "gaps": gaps,
    }
    from .claims import synthesize

    if query.get("understanding"):
        result["understanding"] = query["understanding"]

    return synthesize(tx, actor, selected, query, result)


def run_query(tx, actor_id, request: QueryRequest, key, session_binding=None):
    actor = authorize(tx, actor_id)
    body = request.model_dump(exclude_none=True)
    if sensitive(body["question"]):
        raise Failure(422, "SENSITIVE_INPUT_REJECTED", "question")
    if any(i not in actor["issuers"] for i in body["issuer_ids"]):
        raise Failure(403, "FORBIDDEN")
    context = None
    if body.get("context_query_id"):
        context = tx.get("query", body["context_query_id"])
        if (
            not context
            or context["author_id"] != actor_id
            or not session_binding
            or context.get("session_binding") != session_binding
        ):
            raise Failure(403, "FORBIDDEN")
    if not key or len(key) > 128:
        raise Failure(422, "VALIDATION_ERROR", "Idempotency-Key")
    replay_id = sha(actor_id + "/queries/" + key)
    fingerprint = sha(json.dumps(body, sort_keys=True))
    replay = tx.get("replay", replay_id)
    if replay:
        if replay["fingerprint"] != fingerprint:
            raise Failure(409, "IDEMPOTENCY_CONFLICT")
        query = tx.get("query", replay["query_id"])
        if query is None:
            raise Failure(404, "NOT_FOUND")
        for identity in query["candidate_ids"]:
            source = tx.get("source", identity)
            if not grant(tx, actor, source) or (
                identity in query.get("required_excerpt_ids", [])
                and not grant(tx, actor, source, "excerpt")
            ):
                raise Failure(403, "FORBIDDEN")
        return query, False
    from .search_understanding import understand

    context_used = False
    clarification: dict[str, Any] | None = None
    interpreted_input = body["question"]
    if context is not None:
        from datetime import timedelta

        compatible = all(
            context["request"][field] == body[field]
            for field in ("issuer_ids", "as_of_utc", "source_types", "display_timezone")
        )
        compatible = compatible and instant(context["created_at"]) >= instant(
            now()
        ) - timedelta(days=30)
        compatible = compatible and not context["request"]["question"].startswith(
            "Research question removed"
        )
        compatible = (
            compatible
            and len(context.get("analysis_question", context["request"]["question"]))
            <= 8000
        )
        compatible = compatible and all(
            grant(tx, actor, tx.get("source", identity), "model")
            for identity in context["candidate_ids"]
        )
        if not compatible:
            clarification = {
                "status_reason": "CONTEXT_SCOPE_CHANGED",
                "message": "The previous context is no longer compatible or available. Restate the full question with the current filters.",
                "clarification_candidates": [],
            }
        elif re.search(
            r"\b(it|that|those|they|them)\b|^(?:and |what about |how much|why\b)|^\s*(?:20\d{2}|q[1-4])\??\s*$",
            body["question"],
            re.I,
        ):
            context_used = True
            from .conversation import compose_followup

            previous = context.get("analysis_question", context["request"]["question"])
            interpreted_input = compose_followup(
                previous, body["question"], body["as_of_utc"]
            )
    understanding = understand(interpreted_input, body["as_of_utc"])
    understanding["original_question"] = body["question"]
    if context_used and context is not None:
        understanding["context_query_id"] = context["query_id"]
    if (
        re.fullmatch(
            r"\s*(?:numbers|how much|what about it|that|why)\??\s*",
            body["question"],
            re.I,
        )
        and not context
    ):
        clarification = {
            "status_reason": "QUERY_AMBIGUOUS",
            "message": "Specify a topic and period, for example full-year guidance or Q2 revenue year over year.",
            "clarification_candidates": [
                {"question": "What is full-year revenue guidance?"},
                {"question": "Compare Q2 revenue year over year"},
            ],
        }
    analysis_question = understanding["interpreted_question"]
    candidates = eligible_catalog(tx, actor, body)
    identities = [
        identity for identity, digest, has_content in candidates if has_content
    ]
    if has_strict_constraints(interpreted_input):
        identities = [
            identity
            for identity in identities
            if strict_match(tx.get("source", identity), interpreted_input)
        ]
        understanding["strict_constraints"] = True
        understanding["retrieval_stage"] = "strict_constraints"
    eligible_ids = identities[:]
    words = terms(tx, analysis_question)
    overview = is_change_overview(body["question"])
    chronology = bool(re.search(r"\btimeline\b|\bchronolog", analysis_question, re.I))
    if chronology:
        years = set(re.findall(r"\b20\d{2}\b", body["question"]))
        if years:
            identities = [
                identity
                for identity in identities
                if tx.get("source", identity)["publication_or_acceptance_at"][:4]
                in years
            ]
    if overview and identities:
        ranked = tx.connection.execute(
            """SELECT id FROM source_catalog WHERE id=ANY(%s)
            AND parent_id IS NULL ORDER BY available_at DESC,id LIMIT 12""",
            (identities,),
        ).fetchall()
        identities = [row[0] for row in ranked]
    elif words and identities and not chronology:
        ranked = tx.connection.execute(
            """SELECT id FROM search_index
            WHERE id=ANY(%s) AND terms @@ to_tsquery('simple',%s)
            ORDER BY ts_rank(terms,to_tsquery('simple',%s)) DESC,id""",
            (identities, " | ".join(words), " | ".join(words)),
        ).fetchall()
        identities = [row[0] for row in ranked]
    else:
        identities = identities[:12]
    if not overview and not chronology:
        from .semantic_search import hybrid
        from .claims import uncovered_request_terms

        # For a fully understood supported intent, use a selective sparse pool
        # before semantic reranking. Unrecognized aspects retain the whole
        # eligible semantic pool; absence of a precise match also broadens it.
        intent = understanding["intent"]
        if (
            understanding["confidence"] == "high"
            and not has_strict_constraints(interpreted_input)
            and intent in ("guidance", "risk", "financial_comparison")
            and not uncovered_request_terms(
                tx,
                {
                    "request": body,
                    "analysis_question": analysis_question,
                    "understanding": understanding,
                },
                financial=intent == "financial_comparison",
            )
        ):
            concept_words = terms(
                tx,
                (
                    "revenue guidance"
                    if intent != "financial_comparison"
                    else "revenue months"
                ),
            )
            precise = tx.connection.execute(
                "SELECT id FROM search_index WHERE id=ANY(%s) AND terms @@ to_tsquery('simple',%s) ORDER BY id",
                (eligible_ids, " & ".join(concept_words)),
            ).fetchall()
            if precise:
                eligible_ids = [row[0] for row in precise]
                understanding["candidate_strategy"] = "expanded_precision_then_semantic"

        identities = hybrid(
            tx, actor, interpreted_input, eligible_ids, identities, understanding
        )
    query = {
        "query_id": uid(),
        "author_id": actor_id,
        "session_binding": session_binding,
        "scope": actor["scope"],
        "request": body,
        "analysis_question": analysis_question,
        "understanding": understanding,
        "candidate_ids": identities,
        "intent": "change_overview" if overview else "research",
        "retrieval_config_version": (
            "scope-overview-v1" if overview else "hybrid-local-v2"
        ),
        "corpus_hash": "sha256:"
        + sha(
            json.dumps(
                sorted(
                    (identity, digest) for identity, digest, has_content in candidates
                )
            )
        ),
        "created_at": now(),
        "replay_configuration": tx.get("configuration", "replay", {}),
        "run_state": "pending",
    }
    if clarification:
        query["clarification"] = clarification
        query["candidate_ids"] = []
        identities = []
    query["required_excerpt_ids"] = [
        i for i in identities if grant(tx, actor, tx.get("source", i), "excerpt")
    ]
    if re.search(
        r"\b(buy|sell|hold|recommend|prediction)\b|price target", body["question"], re.I
    ):
        query["out_of_scope"] = True
    tx.put("query", query["query_id"], query)
    tx.put(
        "replay", replay_id, {"fingerprint": fingerprint, "query_id": query["query_id"]}
    )
    tx.audit(actor_id, "query", trace=query["query_id"])
    return query, True
