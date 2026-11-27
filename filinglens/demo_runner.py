"""Rehearsal through authenticated public HTTP actions, never fabricated review states."""

from contextlib import contextmanager
import json
import time
import uuid

from .contracts import Closed
from .demo_data import load_corpus, DEMO_ROSTER, expected_demo_issuers
from .controls import artifact_hash
from .research import Failure, authorize
from .storage import now, sha
from pydantic import Field


class DemoFailure(Exception):
    pass


def call(client, method, path, body=None, key=None):
    headers = {"Idempotency-Key": key} if key else {}
    response = (
        client.request(method, path, json=body, headers=headers)
        if body is not None
        else client.request(method, path, headers=headers)
    )
    if response.status_code not in [200, 201, 202]:
        try:
            code = response.json().get("error_code", "HTTP_ERROR")
        except Exception:
            code = "HTTP_ERROR"
        raise DemoFailure(f"{method} {path}: HTTP {response.status_code} {code}")
    return response.json()


@contextmanager
def session(factory, credentials, actor_id):
    if actor_id not in credentials:
        raise DemoFailure("Missing private credentials for " + actor_id)
    with factory() as client:
        result = call(
            client,
            "POST",
            "/api/v1/session",
            {"username": actor_id, "password": credentials[actor_id]},
        )
        client.headers["X-CSRF-Token"] = result["csrf_token"]
        yield client, result["actor"]


def expected(brief):
    return {
        "expected_revision_id": brief["revision_id"],
        "expected_revision": brief["revision"],
        "expected_state": brief["status"],
    }


def verify_all(client, brief):
    done = {item["claim_id"] for item in brief["confirmations"]}
    for claim in brief["answer"].get("claims", []):
        if claim["claim_id"] in done:
            continue
        path = f"/api/v1/briefs/{brief['brief_id']}/revisions/{brief['revision_id']}/claims/{claim['claim_id']}"
        receipts = []
        for identity in claim["evidence_ids"]:
            receipt = call(
                client,
                "POST",
                path + "/inspect",
                {"evidence_id": identity, "evidence_hash": claim["evidence_hash"]},
            )
            receipts.append(receipt["inspection_id"])
        call(
            client,
            "POST",
            path + "/verify",
            {"evidence_hash": claim["evidence_hash"], "inspection_ids": receipts},
        )


def prepare_workflows(factory, credentials, run_id=None):
    corpus, _ = load_corpus()
    run_id = run_id or uuid.uuid4().hex
    actors = []
    for identity in sorted(set(credentials) | set(DEMO_ROSTER)):
        with session(factory, credentials, identity) as (_, actor):
            actors.append(actor)
    reviewers = [actor for actor in actors if actor["role"] == "supervisor"]
    links = []
    for author in actors:
        if author["role"] not in ["analyst", "supervisor"]:
            continue
        issuer = next(
            (
                identity
                for identity in ["alder", "alpine", "cedar"]
                if identity in author["issuers"]
            ),
            None,
        )
        if issuer is None:
            raise DemoFailure("No entitled demo issuer for " + author["id"])
        reviewer = next(
            (
                actor
                for actor in reviewers
                if actor["scope"] == author["scope"] and actor["id"] != author["id"]
            ),
            None,
        )
        states = ["draft", "submitted"] + (["accepted", "returned"] if reviewer else [])
        for state in states:
            prefix = f"demo/{run_id}/{author['id']}/{state}"
            with session(factory, credentials, author["id"]) as (client, _):
                query = call(
                    client,
                    "POST",
                    "/api/v1/queries",
                    {
                        "question": "What is 2026 full-year revenue guidance?",
                        "issuer_ids": [issuer],
                        "as_of_utc": corpus.default_cutoff_utc,
                        "display_timezone": "America/Chicago",
                        "source_types": ["8-K"],
                    },
                    prefix + "/query",
                )
                if query["status"] != "answered" or not query.get("claims"):
                    raise DemoFailure(
                        "Supported workflow query failed for "
                        + author["id"]
                        + ": "
                        + query["status"]
                        + " "
                        + str(query.get("status_reason"))
                    )
                brief = call(
                    client,
                    "POST",
                    "/api/v1/briefs",
                    {"query_id": query["query_id"]},
                    prefix + "/save",
                )
                if state != "draft" and brief["status"] == "draft":
                    verify_all(client, brief)
                    brief = call(
                        client,
                        "POST",
                        f"/api/v1/briefs/{brief['brief_id']}/submit",
                        expected(brief),
                        prefix + "/submit",
                    )
            if state in ["accepted", "returned"] and brief["status"] == "submitted":
                with session(factory, credentials, reviewer["id"]) as (client, _):
                    body = dict(expected(brief), decision=state)
                    if state == "returned":
                        body["reason"] = (
                            "Demo review: explain the renewal assumption before finalizing this brief."
                        )
                    brief = call(
                        client,
                        "POST",
                        f"/api/v1/briefs/{brief['brief_id']}/review",
                        body,
                        prefix + "/review",
                    )
            if brief["status"] != state:
                raise DemoFailure(
                    "Rehearsal state changed; prepare a new run for " + author["id"]
                )
            links.append(
                {
                    "brief_id": brief["brief_id"],
                    "author_id": author["id"],
                    "label": "Demo " + state.title(),
                }
            )
    return {"run_id": run_id, "demo_id": corpus.demo_id, "briefs": links}


class PreparedBrief(Closed):
    brief_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    author_id: str
    label: str = Field(min_length=1, max_length=100)


class PreparedRun(Closed):
    run_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    demo_id: str
    briefs: list[PreparedBrief] = Field(min_length=1, max_length=100)


def publish_workflows(tx, actor_id, payload):
    authorize(tx, actor_id, ("compliance",))
    configuration = tx.get("configuration", "demo")
    if not configuration or payload.demo_id != configuration["demo_id"]:
        raise Failure(409, "DEMO_NOT_PREPARED")
    mark = sha(json.dumps(payload.model_dump(), sort_keys=True))
    previous = tx.get("demo_run", payload.run_id)
    if previous and previous["fingerprint"] != mark:
        raise Failure(409, "IDEMPOTENCY_CONFLICT")
    for item in payload.briefs:
        brief = tx.get("brief", item.brief_id)
        revision = tx.get("revision", brief["current_revision_id"]) if brief else None
        if not revision or revision["author_id"] != item.author_id:
            raise Failure(422, "INVALID_DEMO_REFERENCE")
    record = dict(payload.model_dump(), fingerprint=mark, prepared_at=now())
    tx.put("demo_run", payload.run_id, record)
    tx.put("configuration", "demo_workflows", record)
    tx.audit(actor_id, "demo_workflows_prepared", scope=payload.run_id)
    return record


def preflight(factory, credentials):
    corpus, digest = load_corpus()
    rows = []
    users = []
    run_ids = set()
    checked_at = now()

    def check(actor, case, operation):
        started = time.monotonic()
        try:
            details = operation()
            rows.append(
                {
                    "actor_id": actor,
                    "case_id": case,
                    "passed": True,
                    "seconds": str(time.monotonic() - started),
                    **details,
                }
            )
        except Exception as error:
            # Fixed case names and sanitized failures only; never serialize sessions or credentials.
            message = (
                str(error) if isinstance(error, DemoFailure) else type(error).__name__
            )
            rows.append(
                {
                    "actor_id": actor,
                    "case_id": case,
                    "passed": False,
                    "failure": message,
                    "seconds": str(time.monotonic() - started),
                }
            )

    missing = sorted(set(DEMO_ROSTER) - set(credentials))
    if missing:
        rows.append(
            {
                "actor_id": "workspace",
                "case_id": "account-roster",
                "passed": False,
                "failure": "Missing private credentials for: " + ", ".join(missing),
            }
        )
    else:
        rows.append(
            {
                "actor_id": "workspace",
                "case_id": "account-roster",
                "passed": True,
                "expected_accounts": len(DEMO_ROSTER),
            }
        )

    for identity in sorted(set(credentials) | set(DEMO_ROSTER)):
        try:
            with session(factory, credentials, identity) as (client, actor):
                if identity in DEMO_ROSTER:
                    if actor["role"] != DEMO_ROSTER[identity] or actor["scope"] != (
                        "outside" if identity == "outsider" else "desk"
                    ):
                        raise DemoFailure("Expected demo role/scope is unavailable")
                    if set(actor["issuers"]) & {
                        "alder",
                        "alpine",
                        "cedar",
                    } != expected_demo_issuers(identity):
                        raise DemoFailure("Expected demo issuer scope is unavailable")
                users.append(
                    {
                        "actor_id": identity,
                        "role": actor["role"],
                        "scope": actor["scope"],
                    }
                )
                info = call(client, "GET", "/api/v1/demo/status")
                if not info["prepared"]:
                    raise DemoFailure("Demo corpus is not prepared")
                if not info["run_id"]:
                    raise DemoFailure("Demo workflow run is not prepared")
                run_ids.add(info["run_id"])
                if len(run_ids) != 1:
                    raise DemoFailure("Demo workflow run changed during preflight")
                check(identity, "demo-guide", lambda: guide_check(client))
                if actor["role"] in ["analyst", "supervisor"]:
                    if not info["issuer_ids"]:
                        raise DemoFailure("No entitled demo issuer")
                    for issuer in info["issuer_ids"]:
                        for recipe in corpus.recipes:
                            check(
                                identity,
                                issuer + "/" + recipe.id,
                                lambda issuer=issuer, recipe=recipe: recipe_check(
                                    client, issuer, recipe
                                ),
                            )

                    def own_work():
                        if info["missing_workflow_states"]:
                            raise DemoFailure(
                                "Current-run work missing: "
                                + ", ".join(info["missing_workflow_states"])
                                + "; prepare a new run"
                            )
                        own = [
                            item
                            for item in info["briefs"]
                            if item["author_id"] == identity
                        ]
                        states = set()
                        for item in own:
                            brief = call(
                                client, "GET", "/api/v1/briefs/" + item["brief_id"]
                            )
                            if (
                                brief["status"] != item["status"]
                                or brief["evidence_validity"] != "current"
                                or not brief["answer"]["claims"]
                            ):
                                raise DemoFailure(
                                    "Current-run saved work is no longer ready"
                                )
                            states.add(brief["status"])
                        return {
                            "states": sorted(states),
                            "prepared_links": len(own),
                        }

                    check(identity, "owned-work", own_work)
                    if actor["role"] == "supervisor":

                        def review_queue():
                            queue = call(client, "GET", "/api/v1/briefs/review-queue")[
                                "items"
                            ]
                            current_pending = {
                                item["brief_id"]
                                for item in info["briefs"]
                                if item["author_id"] != identity
                                and item["status"] == "submitted"
                            }
                            if not current_pending.intersection(
                                item["brief_id"] for item in queue
                            ):
                                raise DemoFailure(
                                    "Review queue is empty; prepare a new run"
                                )
                            if any(brief["author_id"] == identity for brief in queue):
                                raise DemoFailure("Self-review item in queue")
                            for brief_id in current_pending:
                                brief = call(
                                    client, "GET", "/api/v1/briefs/" + brief_id
                                )
                                if (
                                    brief["status"] != "submitted"
                                    or brief["evidence_validity"] != "current"
                                    or not brief["answer"]["claims"]
                                ):
                                    raise DemoFailure(
                                        "Current-run review work is no longer ready"
                                    )
                            return {"submitted_revisions": len(queue)}

                        check(identity, "review-queue", review_queue)
                if actor["role"] in ["operator", "compliance", "owner"]:

                    def operations():
                        status = call(client, "GET", "/api/v1/ops/status")
                        if not status["jobs"] or not status["checkpoints"]:
                            raise DemoFailure("Operational demo evidence missing")
                        if status["control"]["state"] != "enabled":
                            raise DemoFailure(
                                "Synthesis is paused/stopped; restoration gate remains required"
                            )
                        return {
                            "jobs": len(status["jobs"]),
                            "checkpoints": len(status["checkpoints"]),
                            "synthesis": status["control"]["state"],
                        }

                    check(identity, "operations", operations)
                if actor["role"] in ["compliance", "owner"]:

                    def evidence():
                        reports = call(client, "GET", "/api/v1/evaluations/reports")[
                            "reports"
                        ]
                        audit = call(client, "GET", "/api/v1/audit/events")["events"]
                        if not reports or not audit:
                            raise DemoFailure("Report/audit evidence missing")
                        return {"reports": len(reports), "audit_events": len(audit)}

                    check(identity, "reports-and-audit", evidence)
        except Exception as error:
            message = (
                str(error) if isinstance(error, DemoFailure) else type(error).__name__
            )
            rows.append(
                {
                    "actor_id": identity,
                    "case_id": "session-and-scope",
                    "passed": False,
                    "failure": message,
                }
            )
    return {
        "demo_id": corpus.demo_id,
        "manifest_hash": digest,
        "artifact_hash": artifact_hash(),
        "run_ids": sorted(run_ids),
        "mode": "fixture",
        "checked_at": checked_at,
        "verdict": (
            "READY" if rows and all(row["passed"] for row in rows) else "BLOCKED"
        ),
        "users": users,
        "passed": sum(row["passed"] for row in rows),
        "failed": sum(not row["passed"] for row in rows),
        "checks": rows,
        "limits": "Readiness applies to these exact inputs and current rights/controls/workflow state. No live, human, operating or release gate is promoted.",
    }


def guide_check(client):
    response = client.get("/ui/demo-guide")
    if response.status_code != 200 or "Demo guide" not in response.text:
        raise DemoFailure("Demo guide is unavailable")
    return {"http_status": 200}


def recipe_check(client, issuer, recipe):
    body = {
        "question": recipe.question,
        "issuer_ids": [issuer],
        "as_of_utc": recipe.as_of_utc,
        "display_timezone": "America/Chicago",
        "source_types": recipe.source_types,
    }
    key = "preflight-" + uuid.uuid4().hex
    result = call(client, "POST", "/api/v1/queries", body, key)
    if result["status"] != recipe.expected_status:
        raise DemoFailure(
            "Expected " + recipe.expected_status + ", received " + result["status"]
        )
    evidence = result["search_results"]
    claims = result.get("claims", [])
    if not evidence or len(claims) < recipe.minimum_claims:
        raise DemoFailure("Expected evidence/material statements are missing")
    if recipe.evidence_type and not any(
        item["evidence"]["metadata"]["source_type"] == recipe.evidence_type
        for item in evidence
    ):
        raise DemoFailure("Expected data type missing")
    if recipe.claim_type and not any(
        claim["claim_type"] == recipe.claim_type for claim in claims
    ):
        raise DemoFailure("Expected supported statement type missing")
    if recipe.percent_change and not any(
        item["percent_change"] == recipe.percent_change
        for item in result.get("computations", [])
    ):
        raise DemoFailure("Expected exact numeric result missing")
    for source_id in claims[0]["evidence_ids"]:
        passage = call(client, "GET", "/api/v1/passages/" + source_id)
        if passage["display"] != "excerpt":
            raise DemoFailure("Exact entitled evidence is not available")
    response = client.post(
        "/ui/queries",
        json=body,
        headers={"Idempotency-Key": key},
    )
    if response.status_code != 200:
        try:
            code = response.json().get("error_code", "HTTP_ERROR")
        except ValueError:
            code = "HTTP_ERROR"
        raise DemoFailure(f"Browser action: HTTP {response.status_code} {code}")
    if "No eligible matching evidence." in response.text:
        raise DemoFailure("Browser action returned no evidence")
    return {
        "status": result["status"],
        "evidence_count": len(evidence),
        "claim_count": len(claims),
        "query_id": result["query_id"],
        "corpus_manifest_hash": result["provenance"]["corpus_manifest_hash"],
        "browser_action_status": response.status_code,
    }
