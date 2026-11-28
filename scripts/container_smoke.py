"""Exercise the actual Compose package with disposable PostgreSQL/TLS fixtures on Linux."""

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import secrets
import socket
import ssl
import subprocess
import tempfile
import time

import httpx
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID


ROOT = Path(__file__).resolve().parent.parent
POSTGRES = "postgres:16.16-bookworm@sha256:cd0e9518bda5f2ea667ff84d22795d089720c883f288e215d97ce57437e8ef37"


def certificate(directory, hostname):
    directory.mkdir(mode=0o755)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, hostname)])
    cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject).public_key(key.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(datetime.now(timezone.utc) - timedelta(minutes=5))
        .not_valid_after(datetime.now(timezone.utc) + timedelta(days=2))
        .add_extension(x509.SubjectAlternativeName([x509.DNSName(hostname), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), False)
        .sign(key, hashes.SHA256()))
    (directory / "server.key").write_bytes(key.private_bytes(serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    (directory / "server.crt").write_bytes(cert.public_bytes(serialization.Encoding.PEM))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if os.name != "posix":
        raise RuntimeError("This Docker-host verification targets Linux")
    project = "fl-check-" + secrets.token_hex(6)
    with tempfile.TemporaryDirectory(prefix=project + "-") as temporary:
        private = Path(temporary)
        private.chmod(0o700)
        operator = private / "operator"
        operator.mkdir(mode=0o755)
        app_tls, db_tls = private / "app-tls", private / "db-tls"
        certificate(app_tls, "localhost")
        certificate(db_tls, "postgres")
        # The outer 0700 directory protects host files. Bind-mounted fixture directories need traversal.
        for directory in [operator, app_tls, db_tls]: directory.chmod(0o755)
        for path in app_tls.iterdir(): path.chmod(0o644)
        db_password, root_password = secrets.token_hex(24), secrets.token_hex(24)
        (private / "database_dsn").write_text("host=postgres port=5432 dbname=filinglens user=filinglens_app password=" + db_password + " sslmode=verify-full sslrootcert=/run/secrets/database_ca")
        (private / "bootstrap-password").write_text(root_password)
        (private / "database-ca.crt").write_bytes((db_tls / "server.crt").read_bytes())
        (private / "app.crt").write_bytes((app_tls / "server.crt").read_bytes())
        (private / "app.key").write_bytes((app_tls / "server.key").read_bytes())
        (private / "app-ca.crt").write_bytes((app_tls / "server.crt").read_bytes())
        (private / "oidc-client-secret").write_text("")
        (private / "session-key").write_text(secrets.token_urlsafe(32))
        init = private / "database-init"
        init.mkdir(mode=0o755)
        (init / "create.sql").write_text("CREATE ROLE filinglens_app LOGIN PASSWORD '" + db_password + "';\nCREATE DATABASE filinglens OWNER filinglens_app;\n")
        accounts, passwords = [], {}
        for name, role in [("researcher", "analyst"), ("reviewer", "supervisor"), ("ops", "operator"), ("policy", "compliance"), ("sponsor", "owner")]:
            passwords[name] = secrets.token_urlsafe(24)
            (operator / (name + ".password")).write_text(passwords[name])
            accounts.append({"id": name, "role": role, "scope": "desk", "password_file": "/configuration/" + name + ".password"})
        universe = {"issuers": [{"issuer_id": "example", "cik": "0000000001", "legal_name": "Container Test Example"}],
            "aliases": [{"issuer_id": "example", "alias": "0000000001", "effective_from": "2000-01-01T00:00:00Z", "effective_until": None}],
            "grants": {"researcher": ["example"], "reviewer": ["example"]}}
        (operator / "bootstrap.json").write_text(json.dumps({"accounts": accounts, "universe": universe, "source_ids": ["operator-capture"]}))
        (operator / "policy.json").write_text(json.dumps({"source_id": "operator-capture", "changes": {"metadata": True, "excerpt": True, "index": True, "retain": True, "model": True, "embed": True}}))
        source = dict(json.loads((ROOT / "fixtures/F1.json").read_text()), evidence_id="container-record", source_id="operator-capture", issuer_id="example", item_id="0000000001-26-000001")
        (operator / "record.json").write_text(json.dumps(source))
        for path in operator.iterdir(): path.chmod(0o644)
        for path in private.iterdir():
            if path.is_file(): path.chmod(0o644)
        with socket.socket() as reserved:
            reserved.bind(("127.0.0.1", 0))
            port = reserved.getsockname()[1]
        origin = "https://localhost:" + str(port)
        env = {**os.environ, "FILINGLENS_PUBLIC_URL": origin, "FILINGLENS_HOST_PORT": str(port),
            "FILINGLENS_SECRETS_DIR": str(private), "FILINGLENS_OPERATOR_CONFIG": str(operator), "FILINGLENS_AUTH": "local"}
        override = {"services": {"postgres": {"image": POSTGRES,
            "environment": {"POSTGRES_PASSWORD_FILE": "/run/secrets/bootstrap-password", "POSTGRES_INITDB_ARGS": "--auth-host=scram-sha-256"},
            "volumes": [str(db_tls) + ":/database-certs:ro", str(private / "bootstrap-password") + ":/run/secrets/bootstrap-password:ro", str(init) + ":/docker-entrypoint-initdb.d:ro"],
            "command": ["postgres", "-c", "ssl=on", "-c", "ssl_cert_file=/database-certs/server.crt", "-c", "ssl_key_file=/database-certs/server.key", "-c", "password_encryption=scram-sha-256"],
            "healthcheck": {"test": ["CMD", "pg_isready", "-U", "postgres"], "interval": "2s", "timeout": "3s", "retries": 40}},
            "app": {"depends_on": {"postgres": {"condition": "service_healthy"}}},
            "bootstrap": {"depends_on": {"postgres": {"condition": "service_healthy"}}}}}
        override_path = private / "compose-ci.json"
        override_path.write_text(json.dumps(override))
        base = ["docker", "compose", "--project-name", project, "-f", str(ROOT / "deploy/compose.yml"), "-f", str(override_path)]

        def compose(*arguments, check=True):
            result = subprocess.run(base + list(arguments), cwd=ROOT, env=env, capture_output=True, text=True)
            if check and result.returncode:
                # Keep private fixture details and raw process output out of public evidence.
                raise RuntimeError("Compose verification failed at " + arguments[0])
            return result

        results = {"scope": "Disposable Linux Compose/TLS/PostgreSQL fixture verification, not operator acceptance", "checks": []}
        try:
            subprocess.run(["docker", "run", "--rm", "--network", "none", "--user", "0:0", "-v", str(db_tls) + ":/certs", "filinglens:local", "python", "-c",
                "import os; os.chown('/certs/server.key',999,999); os.chmod('/certs/server.key',0o600)"], check=True, capture_output=True)
            compose("--profile", "setup", "run", "--rm", "storage-init")
            compose("up", "-d", "postgres")
            compose("--profile", "setup", "run", "--rm", "bootstrap", "init", "--file", "/configuration/bootstrap.json")
            results["checks"].append("clean operator bootstrap")
            denied = compose("--profile", "setup", "run", "--rm", "--entrypoint", "python", "bootstrap", "-m", "filinglens", "ingest", "--file", "/configuration/record.json", check=False)
            assert denied.returncode != 0 and "FORBIDDEN" in denied.stderr
            results["checks"].append("source intake denied before explicit rights")
            compose("up", "-d", "app")
            with httpx.Client(base_url=origin, verify=ssl.create_default_context(cafile=str(private / "app-ca.crt")), timeout=10, trust_env=False) as client:
                deadline = time.monotonic() + 60
                while True:
                    try:
                        if client.get("/health/live").status_code == 200: break
                    except httpx.TransportError:
                        pass
                    assert time.monotonic() < deadline, "TLS service did not become live"
                    time.sleep(1)
                assert client.get("/health/ready").status_code == 503
                assert client.get("/", headers={"host": "unapproved.invalid"}).status_code == 400
                compose("exec", "-T", "app", "python", "-m", "filinglens.serve", "health")
                results["checks"].append("real HTTPS, private authority and certificate-verified liveness")
                compose("--profile", "setup", "run", "--rm", "--entrypoint", "python", "bootstrap", "-m", "filinglens", "policy", "--actor", "policy", "--password-file", "/configuration/policy.password", "--file", "/configuration/policy.json")
                compose("--profile", "setup", "run", "--rm", "--entrypoint", "python", "bootstrap", "-m", "filinglens", "ingest", "--file", "/configuration/record.json")
                assert client.get("/health/ready").status_code == 200
                login = client.post("/api/v1/session", json={"username": "researcher", "password": passwords["researcher"]})
                assert login.status_code == 200
                client.headers["x-csrf-token"] = login.json()["csrf_token"]
                answer = client.post("/api/v1/queries", headers={"idempotency-key": "container-test"}, json={
                    "question": "What is the full-year revenue guidance?", "issuer_ids": ["example"],
                    "as_of_utc": "2026-11-20T18:00:00Z", "display_timezone": "UTC", "source_types": ["8-K"]})
                assert answer.status_code == 200 and answer.json()["status"] == "answered"
                assert "assuming timely renewal" in answer.text
                assert client.delete("/api/v1/session").status_code == 200
                results["checks"].append("explicit rights, readiness, authenticated source-grounded answer and sign-out")
                assert client.post("/api/v1/session", json={"username": "reviewer", "password": passwords["reviewer"]}).status_code == 200
                compose("--profile", "setup", "run", "--rm", "--entrypoint", "python", "bootstrap", "-m", "filinglens", "backup", "--actor", "ops", "--password-file", "/configuration/ops.password", "--file", "/var/lib/filinglens/container-backup.enc")
                compose("cp", "app:/var/lib/filinglens/container-backup.enc", str(operator / "restore.enc"))
                (operator / "restore.enc").chmod(0o644)
                (operator / "remove-account.json").write_text(json.dumps({"actor_id": "researcher", "active": False}))
                (operator / "remove-account.json").chmod(0o644)
                compose("--profile", "setup", "run", "--rm", "--entrypoint", "python", "bootstrap", "-m", "filinglens", "remove-account", "--actor", "ops", "--password-file", "/configuration/ops.password", "--file", "/configuration/remove-account.json")
                compose("--profile", "setup", "run", "--rm", "--entrypoint", "python", "bootstrap", "-m", "filinglens", "restore", "--actor", "ops", "--password-file", "/configuration/ops.password", "--file", "/configuration/restore.enc")
                assert client.get("/api/v1/session").status_code == 401
                assert client.post("/api/v1/session", json={"username": "researcher", "password": passwords["researcher"]}).status_code == 401
                assert client.get("/health/ready").status_code == 200
                results["checks"].append("deployment backup/restore CLI preserves post-backup account removal and invalidates sessions")
                compose("restart", "app")
                deadline = time.monotonic() + 40
                while True:
                    try:
                        if client.get("/health/ready").status_code == 200: break
                    except httpx.TransportError:
                        pass
                    assert time.monotonic() < deadline
                    time.sleep(1)
                assert client.get("/api/v1/session").status_code == 401
                results["checks"].append("restart preserves sources and does not revive signed-out session")
            user = compose("exec", "-T", "app", "id", "-u").stdout.strip()
            assert user == "10001"
            results["checks"].append("application runs as UID 10001")
            results["passed"] = len(results["checks"])
            results["failed"] = 0
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(results, indent=2) + "\n")
            print(json.dumps(results))
        finally:
            compose("down", "--volumes", "--remove-orphans", check=False)
            # PostgreSQL required a UID-999 private key in the disposable fixture directory.
            subprocess.run(["docker", "run", "--rm", "--network", "none", "--user", "0:0", "-v", str(db_tls) + ":/certs", "filinglens:local", "python", "-c",
                "import os; os.chown('/certs/server.key'," + str(os.getuid()) + "," + str(os.getgid()) + ")"], capture_output=True)


if __name__ == "__main__":
    main()
