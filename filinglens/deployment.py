"""Operator configuration and bounded HTTP transport controls."""

from dataclasses import dataclass
import os
from pathlib import Path
from urllib.parse import urlsplit

from psycopg.conninfo import conninfo_to_dict
from starlette.responses import JSONResponse

from .storage import Config, Store


class DeploymentError(Exception):
    """A safe configuration code, without rejected values or credentials."""


def authority(value):
    parsed = urlsplit("https://" + value)
    if not parsed.hostname or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment or any(c.isspace() for c in value):
        raise DeploymentError("INVALID_AUTHORITY")
    return parsed.hostname.encode("idna").decode().lower(), parsed.port or 443


@dataclass(frozen=True)
class Deployment:
    production: bool
    public_url: str = ""
    auth_method: str = "local"
    oidc_issuer: str = ""
    oidc_client_id: str = ""
    client_secret_file: Path | None = None
    session_key_file: Path | None = None

    @classmethod
    def environment(cls):
        mode = os.environ.get("FILINGLENS_MODE", "demo")
        if mode not in {"demo", "production"}:
            raise DeploymentError("INVALID_MODE")
        if mode == "demo":
            return cls(False)
        origin = os.environ.get("FILINGLENS_PUBLIC_URL", "")
        parsed = urlsplit(origin)
        if (
            parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.path not in {"", "/"} or parsed.query or parsed.fragment
            or "*" in origin
        ):
            raise DeploymentError("HTTPS_PUBLIC_ORIGIN_REQUIRED")
        parsed.port  # Reject malformed ports before starting a server.
        host, port = authority(parsed.netloc)
        host = "[" + host + "]" if ":" in host else host
        origin = "https://" + host + (":" + str(port) if port != 443 else "")
        if not os.environ.get("FILINGLENS_HOME") or not Path(os.environ["FILINGLENS_HOME"]).is_absolute():
            raise DeploymentError("ABSOLUTE_PRIVATE_HOME_REQUIRED")
        private_home = Path(os.environ["FILINGLENS_HOME"]).resolve()
        source_root = Path(__file__).resolve().parent.parent
        if private_home.is_relative_to(source_root) or source_root.is_relative_to(private_home):
            raise DeploymentError("PRIVATE_HOME_OUTSIDE_SOURCE_REQUIRED")
        if not (os.environ.get("FILINGLENS_DSN") or os.environ.get("FILINGLENS_DSN_FILE")):
            raise DeploymentError("EXPLICIT_DATABASE_REQUIRED")
        dsn = conninfo_to_dict(Config.environment().dsn)
        if dsn.get("sslmode") != "verify-full" or not Path(dsn.get("sslrootcert", "")).is_file():
            raise DeploymentError("VERIFIED_DATABASE_TLS_REQUIRED")
        if os.environ.get("FILINGLENS_WORKER_ENABLED", "0") != "0":
            raise DeploymentError("REPLAY_WORKER_DISABLED_IN_PRODUCTION")
        auth = os.environ.get("FILINGLENS_AUTH", "local")
        if auth not in {"local", "oidc"}:
            raise DeploymentError("INVALID_AUTH_METHOD")
        if auth == "local":
            return cls(True, origin.rstrip("/"))
        issuer = os.environ.get("FILINGLENS_OIDC_ISSUER", "")
        issuer_url = urlsplit(issuer)
        if issuer_url.scheme != "https" or not issuer_url.hostname or issuer_url.username or issuer_url.password or issuer_url.query or issuer_url.fragment:
            raise DeploymentError("HTTPS_OIDC_ISSUER_REQUIRED")
        client_id = os.environ.get("FILINGLENS_OIDC_CLIENT_ID", "")
        secret = Path(os.environ.get("FILINGLENS_OIDC_CLIENT_SECRET_FILE", ""))
        session = Path(os.environ.get("FILINGLENS_SESSION_KEY_FILE", ""))
        if not client_id or not secret.is_file() or not secret.read_text(encoding="utf-8").strip() or not session.is_file() or len(session.read_text(encoding="utf-8").strip()) < 32:
            raise DeploymentError("PRIVATE_OIDC_SETTINGS_REQUIRED")
        return cls(True, origin.rstrip("/"), auth, issuer, client_id, secret, session)

    def validate_runtime(self, store):
        if not self.production:
            return
        if (store.config.home / "credentials.json").exists() or (store.config.home / "approval-private.key").exists():
            raise DeploymentError("DEMO_OR_SIGNING_SECRETS_IN_RUNTIME")
        from .semantic_model import encoder
        encoder()  # Validate pinned model bytes and warm the local encoder before accepting traffic.
        with store.transaction() as tx:
            if not tx.get("configuration", "deployment") or tx.get("configuration", "demo"):
                raise DeploymentError("OPERATOR_BOOTSTRAP_REQUIRED")
            role = tx.connection.execute(
                "SELECT rolsuper,rolcreaterole,rolcreatedb FROM pg_roles WHERE rolname=current_user"
            ).fetchone()
            if not role or any(role):
                raise DeploymentError("UNPRIVILEGED_DATABASE_ROLE_REQUIRED")


def readiness(store):
    """Operational serving check, not business acceptance or a release approval."""
    try:
        if (store.config.home / "maintenance.flag").exists():
            return False
        with store.transaction() as tx:
            from .ledger import synchronized
            eligible = [p["source_id"] for p in tx.list("policy") if p.get("metadata") and p.get("index")
                        and p.get("retain") and not p.get("revoked") and not p.get("isolated")]
            return bool(synchronized(tx) and tx.connection.execute(
                "SELECT EXISTS (SELECT 1 FROM source_catalog WHERE source_id=ANY(%s) AND has_content)",
                (eligible,),
            ).fetchone()[0])
    except Exception:
        return False


class HttpControls:
    """Apply limits and headers before authentication, including failure responses."""

    max_body = 1_048_576

    def __init__(self, app, deployment):
        self.app = app
        self.deployment = deployment

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def safe_send(message):
            if message["type"] == "http.response.start":
                headers = {
                    b"cache-control": b"no-store", b"x-content-type-options": b"nosniff",
                    b"referrer-policy": b"no-referrer",
                    b"content-security-policy": b"default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
                    b"permissions-policy": b"camera=(), microphone=(), geolocation=()",
                }
                if self.deployment.production and scope["scheme"] == "https":
                    headers[b"strict-transport-security"] = b"max-age=31536000"
                message["headers"] = [(k, v) for k, v in message.get("headers", []) if k.lower() not in headers] + list(headers.items())
            await send(message)

        async def reject(status, code):
            from .storage import uid
            response = JSONResponse(status_code=status, content={
                "error_code": code, "message": "The request could not be accepted.",
                "field_errors": [], "trace_id": uid(),
            })
            await response(scope, receive, safe_send)

        if self.deployment.production:
            hosts = [v.decode("latin1").lower() for k, v in scope["headers"] if k.lower() == b"host"]
            try:
                valid_host = len(hosts) == 1 and authority(hosts[0]) == authority(urlsplit(self.deployment.public_url).netloc)
            except (ValueError, DeploymentError, UnicodeError):
                valid_host = False
            if not valid_host:
                return await reject(400, "INVALID_HOST")
            if scope["scheme"] != "https":
                return await reject(426, "HTTPS_REQUIRED")
        lengths = [v for k, v in scope["headers"] if k.lower() == b"content-length"]
        if lengths and (len(lengths) != 1 or not lengths[0].isdigit()):
            return await reject(400, "MALFORMED_REQUEST")
        if lengths and int(lengths[0]) > self.max_body:
            return await reject(413, "REQUEST_TOO_LARGE")
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > self.max_body:
                return await reject(413, "REQUEST_TOO_LARGE")
            if not message.get("more_body", False):
                break
        delivered = False

        async def buffered_receive():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, buffered_receive, safe_send)
