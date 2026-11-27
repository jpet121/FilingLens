from datetime import datetime, timedelta, timezone
import secrets
import logging
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, ConfigDict, Field

from .storage import Config, Store, check_password, password_record, now, sha
from .authentication import login_limit, issue_session, session_cookie, identity_binding
from .contracts import (
    QueryRequest,
    SaveBrief,
    Inspection,
    Confirmation,
    Expected,
    Review,
    RevisionRequest,
    Pause,
    Restore,
    IncidentRestore,
    Correction,
    Retry,
    instant,
)
from . import briefs
from . import controls
from .runner import execute_query, budget
from .wire import QueryResponse, Evidence, BriefView, BriefList, EvidenceRead, Error
from . import wire
from .research import Failure, authorize, evidence, run_query, project_query
from .worker import job_view
from .background import worker_lifespan
from starlette.exceptions import HTTPException
from starlette.concurrency import run_in_threadpool


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=256)


def create_app() -> FastAPI:
    from .deployment import Deployment, HttpControls, readiness
    deployment = Deployment.environment()
    store = Store(Config.environment())
    deployment.validate_runtime(store)
    dummy_password = password_record(secrets.token_urlsafe(32), iterations=600000)
    app = FastAPI(
        title="FilingLens",
        version="0.2.0",
        docs_url=None if deployment.production else "/docs",
        redoc_url=None if deployment.production else "/redoc",
        openapi_url=None if deployment.production else "/openapi.json",
        lifespan=worker_lifespan(store),
        responses={
            code: {"model": Error}
            for code in [400, 401, 403, 404, 409, 415, 422, 429, 500, 503]
        },
    )
    app.openapi_version = "3.1.2"
    root = Path(__file__).resolve().parent.parent
    templates = Jinja2Templates(directory=str(root / "templates"))
    templates.env.globals["production"] = deployment.production
    templates.env.globals["auth_oidc"] = deployment.auth_method == "oidc"
    templates.env.filters["local_time"] = (
        lambda value, zone: instant(value).astimezone(ZoneInfo(zone)).isoformat()
    )
    app.mount("/static", StaticFiles(directory=root / "static"), name="static")

    @app.exception_handler(HTTPException)
    async def http_failure(request, failure):
        return JSONResponse(
            status_code=failure.status_code,
            content={
                "error_code": (
                    "NOT_FOUND" if failure.status_code == 404 else "HTTP_ERROR"
                ),
                "message": "The request could not be completed.",
                "field_errors": [],
                "trace_id": secrets.token_hex(16),
            },
        )

    def record_rejection(actor_id, code):
        with store.transaction() as tx:
            tx.audit(actor_id, "request_rejected", code)

    @app.exception_handler(Failure)
    async def domain_failure(request, failure):
        fields = (
            [{"field": failure.field, "code": "INVALID_VALUE"}] if failure.field else []
        )
        actor = getattr(request.state, "actor", None)
        await run_in_threadpool(
            record_rejection, actor["id"] if actor else "anonymous", failure.code
        )
        return JSONResponse(
            status_code=failure.status,
            content={
                "error_code": failure.code,
                "message": "The request could not be completed. Check permissions, fields or current state.",
                "field_errors": fields,
                "trace_id": secrets.token_hex(16),
            },
        )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, failure):
        names = {
            "question",
            "issuer_ids",
            "as_of_utc",
            "display_timezone",
            "source_types",
            "query_id",
            "reason",
            "username",
            "password",
            "expected_revision_id",
            "expected_revision",
            "expected_state",
            "decision",
            "evidence_id",
            "evidence_hash",
            "inspection_ids",
            "expected_version",
            "incident_id",
            "evidence",
            "claim_id",
            "replacement_support_record_id",
            "job_id",
            "expected_job_version",
        }
        fields = []
        malformed = False
        for item in failure.errors():
            field = next(
                (str(p) for p in item["loc"][1:] if str(p) in names), "request"
            )
            code = (
                "UNKNOWN_FIELD"
                if item["type"] == "extra_forbidden"
                else (
                    "REQUIRED"
                    if item["type"] == "missing"
                    else (
                        "MAX_LENGTH_EXCEEDED"
                        if item["type"] == "string_too_long"
                        else "INVALID_VALUE"
                    )
                )
            )
            data = {"field": field, "code": code}
            if code == "MAX_LENGTH_EXCEEDED":
                data["limit"] = item["ctx"]["max_length"]
            fields.append(data)
            malformed = malformed or item["type"] == "json_invalid"
        return JSONResponse(
            status_code=400 if malformed else 422,
            content={
                "error_code": "MALFORMED_REQUEST" if malformed else "VALIDATION_ERROR",
                "message": "Correct the indicated fields.",
                "field_errors": fields,
                "trace_id": secrets.token_hex(16),
            },
        )

    def error(code=401, name="AUTHENTICATION_REQUIRED"):
        return JSONResponse(
            status_code=code,
            content={
                "error_code": name,
                "message": "Sign in to continue." if code == 401 else "Access denied.",
                "field_errors": [],
                "trace_id": secrets.token_hex(16),
            },
            headers={"Cache-Control": "no-store"},
        )

    def load_session(token):
        with store.transaction() as tx:
            session = tx.get("session", sha(token))
            if session and session["expires"] > now():
                actor = tx.get("user", session["actor_id"])
                if actor and actor["active"] and (not deployment.production or session.get("identity_binding") == identity_binding(actor)):
                    return (
                        {k: v for k, v in actor.items() if k not in {"password", "oidc_subject", "oidc_issuer"}},
                        session["csrf"],
                    )
        return None

    @app.middleware("http")
    async def authentication(request: Request, call_next):
        request.state.actor = None
        token = request.cookies.get("filinglens_session")
        if token and request.url.path not in {"/health/live", "/health/ready"}:
            current = await run_in_threadpool(load_session, token)
            if current:
                request.state.actor, request.state.csrf = current
        protected = (
            request.url.path.startswith("/api/v1/")
            and request.url.path != "/api/v1/session"
        )
        protected = protected or (
            request.url.path.startswith("/ui/") and request.url.path != "/ui/research"
        )
        if protected:
            if request.state.actor is None:
                return error()
            if request.method not in ["GET", "HEAD"] and not secrets.compare_digest(
                request.headers.get("x-csrf-token", ""), request.state.csrf
            ):
                return error(403, "FORBIDDEN")
            if request.method not in ["GET", "HEAD"] and not request.headers.get(
                "content-type", ""
            ).startswith("application/json"):
                return error(415, "UNSUPPORTED_MEDIA_TYPE")
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        )
        return response

    @app.get("/")
    @app.get("/ui/research")
    def research_page(request: Request):
        issuers = []
        default_cutoff = now() if deployment.production else "2026-06-01T09:40:00Z"
        if request.state.actor and request.state.actor["role"] in [
            "analyst",
            "supervisor",
        ]:
            with store.transaction() as tx:
                actor = authorize(tx, request.state.actor["id"])
                issuers = [
                    item
                    for item in tx.list("issuer")
                    if item["issuer_id"] in actor["issuers"]
                ]
                demo = tx.get("configuration", "demo")
                if demo:
                    default_cutoff = demo["default_cutoff_utc"]
        return templates.TemplateResponse(
            request=request,
            name="desk.html",
            context={
                "actor": request.state.actor,
                "issuers": issuers,
                "default_cutoff": default_cutoff,
            },
        )

    from .demo_data import DemoInfo, demo_info

    @app.get("/api/v1/demo/status", response_model=DemoInfo)
    @app.get("/ui/demo-guide", include_in_schema=False)
    def demonstration_guide(request: Request):
        if deployment.production:
            raise HTTPException(status_code=404)
        with store.transaction() as tx:
            info = demo_info(tx, request.state.actor["id"])
            if request.url.path.startswith("/ui/"):
                return templates.TemplateResponse(
                    request=request,
                    name="demo-guide.html",
                    context={"demo": info, "actor": request.state.actor},
                )
            return info

    @app.middleware("http")
    async def sanitized_failure_boundary(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as failure:
            # Never hand exception strings or rejected payloads to a server traceback logger.
            # The stable trace ID is safe for diagnosis without disclosing source material.
            trace_id = secrets.token_hex(16)
            logging.getLogger("filinglens").error(
                "Request failed: trace=%s category=%s", trace_id, type(failure).__name__
            )
            return JSONResponse(
                status_code=503,
                content={
                    "error_code": "UNAVAILABLE",
                    "message": "The service could not complete this request. Retry after recovery.",
                    "field_errors": [],
                    "trace_id": trace_id,
                },
                headers={"Cache-Control": "no-store"},
            )

    @app.post("/api/v1/session", response_model=wire.Session)
    def login(body: Login, request: Request):
        if deployment.auth_method == "oidc":
            return error(403, "FEDERATED_SIGN_IN_REQUIRED")
        origin = request.headers.get("origin")
        if origin and origin != str(request.base_url).rstrip("/"):
            return error(403, "FORBIDDEN")
        with store.transaction() as tx:
            peer = request.client.host if request.client else "unknown"
            retry = login_limit(tx, body.username, peer) if deployment.production else 0
            if retry:
                response = error(429, "SIGN_IN_LIMIT")
                response.headers["Retry-After"] = str(retry)
                return response
            actor = tx.get("user", body.username)
            valid = check_password(body.password, actor["password"] if actor else dummy_password)
            if (
                not actor
                or not actor["active"]
                or not valid
            ):
                if deployment.production:
                    login_limit(tx, body.username, peer, failed=True)
                tx.audit("anonymous", "login", "denied")
                return error()
            token, csrf, safe = issue_session(tx, actor)
        response = JSONResponse({"actor": safe, "csrf_token": csrf})
        return session_cookie(response, token)

    @app.get("/api/v1/session", response_model=wire.Session)
    def session(request: Request):
        if not request.state.actor:
            return error()
        return {"actor": request.state.actor, "csrf_token": request.state.csrf}

    @app.delete("/api/v1/session", response_model=wire.SignedOut)
    def logout(request: Request):
        if not request.state.actor or not secrets.compare_digest(
            request.headers.get("x-csrf-token", ""), request.state.csrf
        ):
            return error(403, "FORBIDDEN")
        with store.transaction() as tx:
            tx.remove("session", sha(request.cookies.get("filinglens_session", "")))
            tx.audit(request.state.actor["id"], "logout")
        response = JSONResponse({"signed_out": True})
        response.delete_cookie(
            "filinglens_session", secure=True, httponly=True, samesite="strict"
        )
        return response

    @app.post(
        "/api/v1/queries",
        response_model=QueryResponse,
        response_model_exclude_unset=True,
    )
    @app.post("/ui/queries", include_in_schema=False)
    def query(body: QueryRequest, request: Request):
        result = execute_query(
            store,
            request.state.actor["id"],
            body,
            request.headers.get("idempotency-key"),
            sha(request.cookies.get("filinglens_session", "")),
        )
        if request.url.path.startswith("/ui/"):
            return templates.TemplateResponse(
                request=request, name="results.html", context={"result": result}
            )
        return result

    @app.get(
        "/api/v1/passages/{evidence_id}",
        response_model=Evidence,
        response_model_exclude_unset=True,
    )
    @app.get(
        "/api/v1/cells/{evidence_id}",
        response_model=Evidence,
        response_model_exclude_unset=True,
    )
    def passage(evidence_id: str, request: Request):
        with store.transaction() as tx:
            actor = authorize(tx, request.state.actor["id"])
            source = tx.get("source", evidence_id)
            if not source:
                raise Failure(403, "FORBIDDEN")
            return evidence(tx, actor, source)

    @app.get(
        "/api/v1/queries/{query_id}",
        response_model=QueryResponse,
        response_model_exclude_unset=True,
    )
    def reopen(query_id: str, request: Request):
        with store.transaction() as tx:
            actor = authorize(tx, request.state.actor["id"])
            saved = tx.get("query", query_id)
            if not saved or saved["author_id"] != actor["id"]:
                raise Failure(403, "FORBIDDEN")
            return project_query(tx, actor, saved)

    @app.get("/api/v1/issuers/resolve", response_model=wire.IssuerResolution)
    def resolve(alias: str, as_of_utc: str, request: Request):
        try:
            at = instant(as_of_utc)
        except ValueError:
            raise Failure(422, "VALIDATION_ERROR", "as_of_utc") from None
        if not alias.strip() or len(alias) > 128:
            raise Failure(422, "VALIDATION_ERROR", "alias")
        with store.transaction() as tx:
            actor = authorize(tx, request.state.actor["id"])
            from .search_suggestions import resolve_issuer

            return resolve_issuer(tx, actor, alias, at)

    @app.post("/api/v1/search/suggestions", response_model=wire.Suggestions)
    def search_suggestions(body: QueryRequest, request: Request):
        from .search_suggestions import suggestions

        with store.transaction() as tx:
            return suggestions(tx, request.state.actor["id"], body)

    @app.get(
        "/api/v1/ops/status",
        response_model=wire.OpsView,
        response_model_exclude_unset=True,
    )
    @app.get("/ui/operations", include_in_schema=False)
    def operations(request: Request):
        with store.transaction() as tx:
            authorize(
                tx, request.state.actor["id"], ("operator", "compliance", "owner")
            )
            jobs = [job_view(j) for j in tx.list("job")]
            from .research import coverage

            aggregate = {"issuers": [i["issuer_id"] for i in tx.list("issuer")]}
            scope = {
                "issuer_ids": aggregate["issuers"],
                "as_of_utc": now(),
                "source_types": ["10-K", "10-Q", "8-K", "news"],
            }
            result = {
                "coverage": coverage(tx, aggregate, scope),
                "checkpoints": tx.list("checkpoint"),
                "jobs": jobs,
                "queue_depth": sum(
                    j["status"] in ["queued", "transient_wait"] for j in jobs
                ),
                "send_receipts": tx.list("source_send"),
                "budget": budget(tx),
                "attempts": [
                    dict(attempt, evidence_ids=[]) for attempt in tx.list("attempt")
                ],
                "control": tx.get(
                    "control",
                    "synthesis",
                    {
                        "version": 0,
                        "state": "enabled",
                        "incident_id": None,
                        "reason": None,
                        "changed_at": now(),
                        "isolations": [],
                    },
                ),
            }
            if request.url.path.startswith("/ui/"):
                return templates.TemplateResponse(
                    request=request,
                    name="operations.html",
                    context={
                        "ops": result,
                        "actor": request.state.actor,
                        "proofs": (
                            tx.list("proof")
                            if request.state.actor["role"] == "owner"
                            else []
                        ),
                    },
                )
            return result

    @app.get(
        "/api/v1/briefs/review-queue",
        response_model=BriefList,
        response_model_exclude_unset=True,
    )
    def review_queue(request: Request):
        with store.transaction() as tx:
            actor = authorize(tx, request.state.actor["id"], ("supervisor",))
            items = []
            for brief in tx.list("brief"):
                revision = tx.get("revision", brief["current_revision_id"])
                if (
                    brief["scope"] == actor["scope"]
                    and brief["author_id"] != actor["id"]
                    and revision["status"] == "submitted"
                ):
                    items.append(briefs.view(tx, actor, brief, revision))
            return {"items": items}

    @app.get(
        "/api/v1/briefs", response_model=BriefList, response_model_exclude_unset=True
    )
    def own_briefs(request: Request):
        with store.transaction() as tx:
            actor = authorize(tx, request.state.actor["id"])
            return {
                "items": [
                    briefs.view(
                        tx, actor, b, tx.get("revision", b["current_revision_id"])
                    )
                    for b in tx.list("brief")
                    if b["author_id"] == actor["id"]
                ]
            }

    @app.post(
        "/api/v1/briefs",
        response_model=BriefView,
        responses={201: {"model": BriefView}},
    )
    def save_brief(body: SaveBrief, request: Request):
        with store.transaction() as tx:
            result, status = briefs.save(
                tx,
                request.state.actor["id"],
                body.query_id,
                request.headers.get("idempotency-key"),
            )
            return JSONResponse(
                BriefView.model_validate(result).model_dump(exclude_unset=True),
                status_code=status,
            )

    @app.get(
        "/api/v1/briefs/{brief_id}",
        response_model=BriefView,
        response_model_exclude_unset=True,
    )
    @app.get(
        "/api/v1/briefs/{brief_id}/revisions/{revision_id}",
        response_model=BriefView,
        response_model_exclude_unset=True,
    )
    @app.get("/ui/briefs/{brief_id}", include_in_schema=False)
    def open_brief(brief_id: str, request: Request, revision_id: str | None = None):
        with store.transaction() as tx:
            actor, brief, revision = briefs.access(
                tx, request.state.actor["id"], brief_id, revision_id
            )
            result = briefs.view(tx, actor, brief, revision)
            if request.url.path.startswith("/ui/"):
                return templates.TemplateResponse(
                    request=request,
                    name="brief.html",
                    context={
                        "brief": result,
                        "own": actor["id"] == revision["author_id"],
                        "reviewable": actor["role"] == "supervisor"
                        and actor["id"] != revision["author_id"]
                        and revision["status"] == "submitted",
                    },
                )
            return result

    @app.post(
        "/api/v1/briefs/{brief_id}/revisions/{revision_id}/claims/{claim_id}/inspect",
        response_model=EvidenceRead,
        response_model_exclude_unset=True,
    )
    def inspect_claim(
        brief_id: str,
        revision_id: str,
        claim_id: str,
        body: Inspection,
        request: Request,
    ):
        with store.transaction() as tx:
            return briefs.inspect(
                tx, request.state.actor["id"], brief_id, revision_id, claim_id, body
            )

    @app.post(
        "/api/v1/briefs/{brief_id}/revisions/{revision_id}/claims/{claim_id}/verify",
        response_model=BriefView,
        response_model_exclude_unset=True,
    )
    def verify_claim(
        brief_id: str,
        revision_id: str,
        claim_id: str,
        body: Confirmation,
        request: Request,
    ):
        with store.transaction() as tx:
            return briefs.verify(
                tx, request.state.actor["id"], brief_id, revision_id, claim_id, body
            )

    @app.post(
        "/api/v1/briefs/{brief_id}/submit",
        response_model=BriefView,
        response_model_exclude_unset=True,
    )
    def submit_brief(brief_id: str, body: Expected, request: Request):
        with store.transaction() as tx:
            return briefs.submit(
                tx,
                request.state.actor["id"],
                brief_id,
                body,
                request.headers.get("idempotency-key"),
            )

    @app.post(
        "/api/v1/briefs/{brief_id}/review",
        response_model=BriefView,
        response_model_exclude_unset=True,
    )
    def review_brief(brief_id: str, body: Review, request: Request):
        with store.transaction() as tx:
            return briefs.review(
                tx,
                request.state.actor["id"],
                brief_id,
                body,
                request.headers.get("idempotency-key"),
            )

    @app.post(
        "/api/v1/briefs/{brief_id}/revisions",
        response_model=BriefView,
        responses={201: {"model": BriefView}},
    )
    def new_revision(brief_id: str, body: RevisionRequest, request: Request):
        with store.transaction() as tx:
            result, status = briefs.revise(
                tx,
                request.state.actor["id"],
                brief_id,
                body,
                request.headers.get("idempotency-key"),
            )
            return JSONResponse(
                BriefView.model_validate(result).model_dump(exclude_unset=True),
                status_code=status,
            )

    @app.put("/api/v1/ops/synthesis-control", response_model=wire.ControlView)
    def pause_synthesis(body: Pause, request: Request):
        with store.transaction() as tx:
            return controls.pause(
                tx,
                request.state.actor["id"],
                body,
                request.headers.get("idempotency-key"),
            )

    @app.post("/api/v1/ops/synthesis-restore", response_model=wire.ControlView)
    def restore_synthesis(body: Restore, request: Request):
        with store.transaction() as tx:
            return controls.restore(
                tx,
                request.state.actor["id"],
                body,
                request.headers.get("idempotency-key"),
            )

    @app.post(
        "/api/v1/ops/incidents/{incident_id}/restore", response_model=wire.ControlView
    )
    def restore_incident(incident_id: str, body: IncidentRestore, request: Request):
        request_body = Restore(
            incident_id=incident_id,
            expected_version=body.expected_version,
            evidence=body.evidence,
        )
        with store.transaction() as tx:
            return controls.restore(
                tx,
                request.state.actor["id"],
                request_body,
                request.headers.get("idempotency-key"),
            )

    @app.get("/api/v1/evaluations/reports", response_model=wire.ReportList)
    def evaluation_reports(request: Request):
        with store.transaction() as tx:
            authorize(tx, request.state.actor["id"], ("compliance", "owner"))
            return {"reports": tx.list("report")}

    @app.get(
        "/api/v1/briefs/{brief_id}/revisions/{revision_id}/claims/{claim_id}/correction-options",
        response_model=wire.ClaimOptions,
        response_model_exclude_unset=True,
    )
    def correction_choices(
        brief_id: str, revision_id: str, claim_id: str, request: Request
    ):
        with store.transaction() as tx:
            return briefs.correction_options(
                tx, request.state.actor["id"], brief_id, revision_id, claim_id
            )

    @app.post(
        "/api/v1/briefs/{brief_id}/correct",
        response_model=BriefView,
        responses={201: {"model": BriefView}},
    )
    def correct_brief(brief_id: str, body: Correction, request: Request):
        with store.transaction() as tx:
            result, status = briefs.correct(
                tx,
                request.state.actor["id"],
                brief_id,
                body,
                request.headers.get("idempotency-key"),
            )
            return JSONResponse(
                BriefView.model_validate(result).model_dump(exclude_unset=True),
                status_code=status,
            )

    @app.get("/api/v1/audit/events", response_model=wire.AuditList)
    def audit_events(request: Request):
        with store.transaction() as tx:
            authorize(tx, request.state.actor["id"], ("compliance", "owner"))
            return {"events": sorted(tx.list("audit"), key=lambda a: a["at"])}

    @app.get("/api/v1/ops/policy-status", response_model=wire.PolicySummary)
    def policy_status(request: Request):
        with store.transaction() as tx:
            authorize(tx, request.state.actor["id"], ("compliance", "owner"))
            return {
                "policy_version": "local-v1",
                "rights_state": (
                    "restricted"
                    if any(p.get("revoked") for p in tx.list("policy"))
                    else "active"
                ),
                "retention_state": "pending",
                "holds": [
                    {
                        "code": "HOLD_ACTIVE",
                        "message": "Restricted records remain under an approved hold.",
                    }
                    for p in tx.list("policy")
                    if p.get("hold")
                ],
            }

    @app.get(
        "/api/v1/ops/recovery-status",
        response_model=wire.RecoverySummary,
        response_model_exclude_unset=True,
    )
    def recovery_status(request: Request):
        with store.transaction() as tx:
            actor = tx.get("user", request.state.actor["id"])
            if (
                not actor
                or not actor["active"]
                or actor["role"] not in ["operator", "compliance", "owner"]
            ):
                raise Failure(403, "FORBIDDEN")
            if (tx.home / "maintenance.flag").exists():
                return {
                    "state": "maintenance",
                    "checkpoint_at": None,
                    "proof_refs": [],
                    "notice": {
                        "code": "MAINTENANCE",
                        "message": "Serving is fenced while recovery is incomplete.",
                    },
                }
            return tx.get(
                "control",
                "recovery",
                {
                    "state": "ready",
                    "checkpoint_at": None,
                    "proof_refs": [],
                    "notice": {
                        "code": "LOCAL_RUNTIME",
                        "message": "No restore rehearsal recorded in this workspace.",
                    },
                },
            )

    @app.get("/api/v1/fence", response_model=wire.Fence)
    def serving_fence(request: Request):
        with store.transaction() as tx:
            actor = authorize(
                tx,
                request.state.actor["id"],
                ("analyst", "supervisor", "operator", "compliance", "owner"),
            )
            return {
                "fence": sha(
                    controls.policy_hash(tx)
                    + str(controls.control(tx)["version"])
                    + str(actor)
                    + str(tx.get("control", "data_version"))
                )
            }

    @app.post(
        "/api/v1/ops/ingest/retry",
        response_model=wire.RetryResult,
        responses={202: {"model": wire.RetryResult}},
    )
    def retry_job(body: Retry, request: Request):
        with store.transaction() as tx:
            actor = authorize(tx, request.state.actor["id"], ("operator",))
            job = tx.get("job", body.job_id)
            if not job:
                raise Failure(403, "FORBIDDEN")
            identity = briefs.replay_identity(
                actor["id"],
                "retry/" + body.job_id,
                request.headers.get("idempotency-key"),
            )
            mark = briefs.fingerprint(body.model_dump())
            replay = tx.get("replay", identity)
            if replay:
                if replay["fingerprint"] != mark:
                    raise Failure(409, "IDEMPOTENCY_CONFLICT")
                return JSONResponse(
                    {
                        "job_id": job["job_id"],
                        "status": job["status"],
                        "job_version": job["job_version"],
                    },
                    status_code=202,
                )
            if (
                job["job_version"] != body.expected_job_version
                or job["status"] != "transient_wait"
                or not job["retry_eligible"]
            ):
                raise Failure(409, "JOB_NOT_RETRYABLE")
            if job["next_eligible_at"] and instant(job["next_eligible_at"]) > instant(
                now()
            ):
                raise Failure(409, "JOB_NOT_RETRYABLE")
            job.update(
                status="queued",
                job_version=job["job_version"] + 1,
                retry_eligible=False,
            )
            tx.put("job", job["job_id"], job)
            tx.put("replay", identity, {"fingerprint": mark})
            tx.audit(actor["id"], "job_retried", scope=job["source_id"])
            return JSONResponse(
                {
                    "job_id": job["job_id"],
                    "status": "queued",
                    "job_version": job["job_version"],
                },
                status_code=202,
            )

    @app.get("/health/live", include_in_schema=False)
    def liveness():
        return {"status": "alive"}

    @app.get("/health/ready", include_in_schema=False)
    def ready():
        available = readiness(store)
        return JSONResponse({"status": "ready" if available else "not_ready"}, status_code=200 if available else 503)

    from .oidc import install
    install(app, store, deployment)
    app.add_middleware(HttpControls, deployment=deployment)
    return app
