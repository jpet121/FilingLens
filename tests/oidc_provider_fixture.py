"""Loopback-only OIDC protocol fixture. It provides no real identity assurance."""

import hashlib
import base64
import json
import os
from pathlib import Path
import secrets
import time
from urllib.parse import parse_qs, urlencode

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from joserfc import jwt
from joserfc.jwk import RSAKey


def create_app():
    home = Path(os.environ["FILINGLENS_TEST_IDENTITY_HOME"])
    configuration = json.loads((home / "provider.json").read_text())
    issuer, origin = configuration["issuer"], configuration["origin"]
    key = RSAKey.generate_key(2048, parameters={"kid": "ephemeral-test-provider"})
    codes = {}
    app = FastAPI(docs_url=None, openapi_url=None, redoc_url=None)

    @app.get("/.well-known/openid-configuration")
    def discovery():
        return {"issuer": issuer, "authorization_endpoint": issuer + "/authorize", "token_endpoint": issuer + "/token",
                "jwks_uri": issuer + "/jwks", "response_types_supported": ["code"], "subject_types_supported": ["public"],
                "id_token_signing_alg_values_supported": ["RS256"], "code_challenge_methods_supported": ["S256"]}

    @app.get("/jwks")
    def keys():
        return {"keys": [key.as_dict(private=False)]}

    @app.get("/authorize")
    def authorize(request: Request):
        fields = dict(request.query_params)
        if fields.get("client_id") != "filinglens-browser-check" or fields.get("redirect_uri") != origin + "/auth/callback" or fields.get("code_challenge_method") != "S256":
            return JSONResponse({"error": "invalid_request"}, status_code=400)
        code = secrets.token_urlsafe(24)
        codes[code] = dict(fields, subject=(home / "selected-subject").read_text().strip(), expires=time.time() + 60)
        return RedirectResponse(origin + "/auth/callback?" + urlencode({"code": code, "state": fields["state"]}), status_code=302)

    @app.post("/token")
    async def token(request: Request):
        fields = {k: v[0] for k, v in parse_qs((await request.body()).decode()).items()}
        record = codes.pop(fields.get("code"), None)
        verifier = fields.get("code_verifier", "")
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        expected_basic = base64.b64encode(("filinglens-browser-check:" + configuration["client_secret"]).encode()).decode()
        if not record or record["expires"] <= time.time() or challenge != record["code_challenge"] or request.headers.get("authorization") != "Basic " + expected_basic:
            return JSONResponse({"error": "invalid_grant"}, status_code=400)
        clock = int(time.time())
        claims = {"iss": issuer, "sub": record["subject"], "aud": "filinglens-browser-check", "iat": clock,
                  "exp": clock + 60, "nonce": record["nonce"], "role": "owner"}
        return {"token_type": "Bearer", "access_token": secrets.token_urlsafe(24),
                "id_token": jwt.encode({"alg": "RS256", "kid": "ephemeral-test-provider"}, claims, key)}

    return app
