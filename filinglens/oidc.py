"""OIDC adapter. External token validation never grants local roles or source rights."""

import json
import logging
import time
import os
import ssl
from urllib.parse import urlsplit

from authlib.integrations.starlette_client import OAuth
from fastapi import Request
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.concurrency import run_in_threadpool
from starlette.middleware.sessions import SessionMiddleware

from .authentication import issue_session, session_cookie
from .storage import sha, uid


class StateCache:
    """Encrypted, expiring, atomically consumed state, shared across app processes."""

    def __init__(self, store):
        self.store = store

    async def set(self, key, value, expires):
        def write():
            with self.store.transaction() as tx:
                for record in tx.list("oidc_state"):
                    if record["expires"] <= time.time():
                        tx.remove("oidc_state", record["id"])
                identity = sha(key)
                tx.put("oidc_state", identity, {"id": identity, "value": value, "expires": time.time() + min(expires, 300)})
        await run_in_threadpool(write)

    async def get(self, key):
        def consume():
            with self.store.transaction() as tx:
                record = tx.get("oidc_state", sha(key))
                if record:
                    tx.remove("oidc_state", sha(key))
                return record["value"] if record and record["expires"] > time.time() else None
        return await run_in_threadpool(consume)

    async def delete(self, key):
        def remove():
            with self.store.transaction() as tx:
                tx.remove("oidc_state", sha(key))
        await run_in_threadpool(remove)


def install(app, store, deployment):
    if deployment.auth_method != "oidc":
        return
    app.add_middleware(SessionMiddleware,
        secret_key=deployment.session_key_file.read_text(encoding="utf-8").strip(), session_cookie="filinglens_oidc",
        max_age=300, same_site="lax", https_only=True, path="/auth")
    oauth = OAuth(cache=StateCache(store))
    for name in ["authlib", "httpx", "httpx2"]:
        logging.getLogger(name).setLevel(logging.WARNING)
    tls = ssl.create_default_context(cafile=os.environ.get("FILINGLENS_OIDC_CA_FILE"))
    remote = oauth.register("identity", client_id=deployment.oidc_client_id,
        client_secret=deployment.client_secret_file.read_text(encoding="utf-8").strip(),
        server_metadata_url=deployment.oidc_issuer.rstrip("/") + "/.well-known/openid-configuration",
        client_kwargs={"scope": "openid", "code_challenge_method": "S256", "timeout": 10, "trust_env": False, "verify": tls})

    async def metadata():
        data = await remote.load_server_metadata()
        if data.get("issuer") != deployment.oidc_issuer:
            raise ValueError("Issuer mismatch")
        for name in ["authorization_endpoint", "token_endpoint", "jwks_uri"]:
            parsed = urlsplit(data.get(name, ""))
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
                raise ValueError("Unsafe provider endpoint")
        # Do not accept symmetric or unsigned ID tokens based on provider metadata.
        data["id_token_signing_alg_values_supported"] = ["RS256", "ES256"]

    def rejected(status=401):
        return JSONResponse(status_code=status, content={
            "error_code": "IDENTITY_SIGN_IN_FAILED", "message": "Sign-in could not be completed. Start again or contact your operator.",
            "field_errors": [], "trace_id": uid(),
        })

    @app.get("/auth/login", include_in_schema=False)
    async def begin(request: Request):
        try:
            await metadata()
            return await remote.authorize_redirect(request, deployment.public_url + "/auth/callback", prompt="login")
        except Exception as error:
            logging.getLogger("filinglens").warning("Identity sign-in failed: category=%s", type(error).__name__)
            return rejected(503)

    def mapped_session(claims):
        with store.transaction() as tx:
            actors = [actor for actor in tx.list("user") if actor.get("oidc_issuer") == claims["iss"]
                      and actor.get("oidc_subject") == claims["sub"] and actor["active"]]
            if len(actors) != 1:
                tx.audit("anonymous", "identity_login", "denied")
                return None
            return issue_session(tx, actors[0])

    @app.get("/auth/callback", include_in_schema=False)
    async def callback(request: Request):
        try:
            await metadata()
            token = await remote.authorize_access_token(request, leeway=30,
                claims_options={"iss": {"essential": True, "value": deployment.oidc_issuer},
                                "sub": {"essential": True}, "exp": {"essential": True}, "iat": {"essential": True}})
            claims = token.get("userinfo")
            if not claims or claims.get("iss") != deployment.oidc_issuer or not isinstance(claims.get("sub"), str):
                return rejected()
            session = await run_in_threadpool(mapped_session, claims)
            if not session:
                return rejected()
            request.session.clear()
            return session_cookie(RedirectResponse("/", status_code=303), session[0])
        except Exception as error:
            request.session.clear()
            logging.getLogger("filinglens").warning("Identity callback failed: category=%s", type(error).__name__)
            return rejected()
