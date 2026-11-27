"""Durable sign-in limits and application session issuance."""

from datetime import datetime, timedelta, timezone
import math
import secrets
import json

from .contracts import instant
from .storage import now, sha


def login_buckets(username, peer):
    return [(sha("account/" + username.casefold()), 5), (sha("peer/" + peer), 20)]


def login_limit(tx, username, peer, failed=False):
    clock = instant(now())
    retry = 0
    for identity, limit in login_buckets(username, peer):
        bucket = tx.get("login_limit", identity)
        if not bucket or clock >= instant(bucket["start"]) + timedelta(seconds=300):
            bucket = {"start": clock.isoformat().replace("+00:00", "Z"), "failures": 0}
        if bucket["failures"] >= limit:
            retry = max(retry, math.ceil((instant(bucket["start"]) + timedelta(seconds=300) - clock).total_seconds()))
        if failed:
            bucket["failures"] += 1
            tx.put("login_limit", identity, bucket)
    return max(1, retry) if retry else 0


def issue_session(tx, actor):
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    tx.put("session", sha(token), {
        "actor_id": actor["id"], "csrf": csrf, "identity_binding": identity_binding(actor),
        "expires": (datetime.now(timezone.utc) + timedelta(hours=8)).isoformat().replace("+00:00", "Z"),
    })
    tx.audit(actor["id"], "login")
    return token, csrf, {k: v for k, v in actor.items() if k not in {"password", "oidc_subject", "oidc_issuer"}}


def identity_binding(actor):
    return sha(json.dumps([actor.get("oidc_issuer"), actor.get("oidc_subject"),
                           actor["role"], actor["scope"], actor["password"]["hash"]]))


def session_cookie(response, token):
    response.set_cookie("filinglens_session", token, secure=True, httponly=True, samesite="strict", max_age=28800)
    return response
