"""Operator deployment behavior through the approved CLI and HTTP seams."""

import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import uuid

from fastapi.testclient import TestClient
import pytest

from filinglens.app import create_app


def command(*arguments):
    return subprocess.run(
        [sys.executable, "-m", "filinglens.deploy", *arguments],
        capture_output=True, text=True,
    )


@pytest.fixture
def deployment(tmp_path, monkeypatch):
    home = tmp_path / "private"
    monkeypatch.setenv("FILINGLENS_MODE", "production")
    monkeypatch.setenv("FILINGLENS_HOME", str(home))
    monkeypatch.setenv("FILINGLENS_DSN", os.environ["FILINGLENS_TEST_DSN"])
    monkeypatch.setenv("FILINGLENS_SCHEMA", "fl_deploy_" + uuid.uuid4().hex)
    monkeypatch.setenv("FILINGLENS_PUBLIC_URL", "https://research.example.test")
    monkeypatch.setenv("FILINGLENS_WORKER_ENABLED", "0")
    accounts = []
    passwords = {}
    for identity, role in [("researcher", "analyst"), ("reviewer", "supervisor"),
                           ("ops", "operator"), ("policy", "compliance"), ("sponsor", "owner")]:
        passwords[identity] = secrets.token_urlsafe(24)
        password_file = tmp_path / (identity + ".password")
        password_file.write_text(passwords[identity])
        accounts.append({"id": identity, "role": role, "scope": "desk", "password_file": str(password_file)})
    manifest = {
        "accounts": accounts,
        "universe": {
            "issuers": [{"issuer_id": "example", "cik": "0000000001", "legal_name": "Operator Example"}],
            "aliases": [{"issuer_id": "example", "alias": "0000000001", "effective_from": "2000-01-01T00:00:00Z", "effective_until": None}],
            "grants": {"researcher": ["example"], "reviewer": ["example"]},
        },
        "source_ids": ["operator-capture"],
    }
    path = tmp_path / "deployment.json"
    path.write_text(json.dumps(manifest))
    return home, path, passwords


def test_operator_bootstrap_has_no_demo_accounts_sources_or_implicit_rights(deployment):
    home, manifest, passwords = deployment
    result = command("init", "--file", str(manifest))
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["accounts"] == 5
    assert not (home / "credentials.json").exists()
    assert not (home / "approval-private.key").exists()
    with TestClient(create_app(), base_url="https://research.example.test") as client:
        assert client.post("/api/v1/session", json={"username": "analyst", "password": passwords["researcher"]}).status_code == 401
        response = client.post("/api/v1/session", json={"username": "researcher", "password": passwords["researcher"]})
        assert response.status_code == 200
        assert response.json()["actor"]["issuers"] == ["example"]
        assert "Fictional filing/news examples" not in client.get("/").text
        assert client.get("/api/v1/demo/status").status_code == 404
        assert client.get("/health/live").json() == {"status": "alive"}
        assert client.get("/health/ready").status_code == 503
    repeated = command("init", "--file", str(manifest))
    assert repeated.returncode != 0
    assert "BOOTSTRAP_NOT_EMPTY" in repeated.stderr


def test_deployment_rejects_wrong_host_plain_http_and_oversized_bodies(deployment):
    _, manifest, _ = deployment
    assert command("init", "--file", str(manifest)).returncode == 0
    with TestClient(create_app(), base_url="https://research.example.test") as client:
        assert client.get("/", headers={"host": "attacker.invalid"}).status_code == 400
        assert client.get("http://research.example.test/").status_code == 426
        response = client.post("/api/v1/session", content=b"x" * 1_048_577)
        assert response.status_code == 413
        assert response.headers["strict-transport-security"] == "max-age=31536000"
        assert response.headers["cache-control"] == "no-store"
        chunks = (b"x" * 524_289 for _ in range(2))
        assert client.post("/api/v1/session", content=chunks).status_code == 413


def test_explicit_default_https_port_accepts_normalized_browser_authority(deployment, monkeypatch):
    _, path, _ = deployment
    monkeypatch.setenv("FILINGLENS_PUBLIC_URL", "https://research.example.test:443")
    assert command("init", "--file", str(path)).returncode == 0
    with TestClient(create_app(), base_url="https://research.example.test") as client:
        assert client.get("/health/live").status_code == 200
        assert client.get("/health/live", headers={"host": "research.example.test:444"}).status_code == 400


def test_failed_login_limit_survives_application_restart(deployment):
    _, manifest, passwords = deployment
    assert command("init", "--file", str(manifest)).returncode == 0
    payload = {"username": "researcher", "password": "incorrect-password"}
    with TestClient(create_app(), base_url="https://research.example.test") as client:
        for _ in range(5):
            assert client.post("/api/v1/session", json=payload).status_code == 401
    with TestClient(create_app(), base_url="https://research.example.test") as client:
        response = client.post("/api/v1/session", json=dict(payload, password=passwords["researcher"]))
        assert response.status_code == 429
        assert 1 <= int(response.headers["retry-after"]) <= 300


def test_deployment_profile_refuses_demo_and_replay_cli_commands(deployment):
    _, manifest, _ = deployment
    assert command("init", "--file", str(manifest)).returncode == 0
    for name in ["init", "seed-demo", "prepare-demo", "load-fixture", "replay", "enqueue", "work"]:
        result = subprocess.run([sys.executable, "-m", "filinglens", name], text=True, capture_output=True)
        assert result.returncode != 0
        assert "DEMO_COMMAND_DISABLED" in result.stderr


def test_operator_account_change_requires_fresh_sign_in_and_preserves_new_role(deployment, tmp_path):
    _, path, passwords = deployment
    assert command("init", "--file", str(path)).returncode == 0
    with TestClient(create_app(), base_url="https://research.example.test") as client:
        payload = {"username": "researcher", "password": passwords["researcher"]}
        assert client.post("/api/v1/session", json=payload).status_code == 200
        account = dict(json.loads(path.read_text())["accounts"][0], role="supervisor")
        updates = tmp_path / "account-update.json"
        updates.write_text(json.dumps({"accounts": [account]}))
        result = command("accounts", "--file", str(updates))
        assert result.returncode == 0, result.stderr
        assert client.get("/api/v1/session").status_code == 401
        assert client.post("/api/v1/session", json=payload).json()["actor"]["role"] == "supervisor"


@pytest.mark.parametrize("setting,value", [
    ("FILINGLENS_PUBLIC_URL", "http://research.example.test"),
    ("FILINGLENS_WORKER_ENABLED", "1"),
    ("FILINGLENS_DSN", "host=127.0.0.1 dbname=filinglens sslmode=require"),
])
def test_invalid_operator_settings_fail_before_creating_runtime(deployment, monkeypatch, setting, value):
    home, path, _ = deployment
    monkeypatch.setenv(setting, value)
    result = command("init", "--file", str(path))
    assert result.returncode != 0
    assert not home.exists()


def test_operator_bootstrap_cannot_write_private_keys_into_installed_source_tree(deployment, tmp_path, monkeypatch):
    import shutil
    _, manifest, _ = deployment
    installed = tmp_path / "installed"
    installed.mkdir()
    shutil.copytree(Path("filinglens"), installed / "filinglens", ignore=shutil.ignore_patterns("__pycache__"))
    dangerous_home = installed / "static" / "runtime"
    monkeypatch.setenv("FILINGLENS_HOME", str(dangerous_home))
    result = subprocess.run([sys.executable, "-m", "filinglens.deploy", "init", "--file", str(manifest)],
                            cwd=installed, text=True, capture_output=True)
    assert result.returncode != 0
    assert "PRIVATE_HOME_OUTSIDE_SOURCE_REQUIRED" in result.stderr
    assert not dangerous_home.exists()


def test_operator_password_files_use_utf8_in_bootstrap_and_administration(deployment, tmp_path):
    _, path, passwords = deployment
    manifest = json.loads(path.read_text())
    policy = next(account for account in manifest["accounts"] if account["id"] == "policy")
    Path(policy["password_file"]).write_text(passwords["policy"] + "é", encoding="utf-8")
    assert command("init", "--file", str(path)).returncode == 0
    policy_file = tmp_path / "unicode-policy.json"
    policy_file.write_text(json.dumps({"source_id": "operator-capture", "changes": {"metadata": True}}))
    result = subprocess.run([sys.executable, "-m", "filinglens", "policy", "--actor", "policy",
        "--password-file", policy["password_file"], "--file", str(policy_file)], text=True, capture_output=True)
    assert result.returncode == 0, result.stderr


def test_recovery_preserves_new_accounts_and_invalidates_old_sessions(deployment, tmp_path):
    _, path, passwords = deployment
    assert command("init", "--file", str(path)).returncode == 0
    manifest = json.loads(path.read_text())
    ops = next(a for a in manifest["accounts"] if a["role"] == "operator")
    snapshot = tmp_path / "snapshot.enc"

    def admin(name):
        return subprocess.run([sys.executable, "-m", "filinglens", name, "--actor", "ops",
            "--password-file", ops["password_file"], "--file", str(snapshot)], text=True, capture_output=True)

    with TestClient(create_app(), base_url="https://research.example.test") as client:
        assert client.post("/api/v1/session", json={"username": "researcher", "password": passwords["researcher"]}).status_code == 200
        assert admin("backup").returncode == 0
        update = tmp_path / "new-account.json"
        update.write_text(json.dumps({"accounts": [dict(manifest["accounts"][0], id="new-researcher")]}))
        assert command("accounts", "--file", str(update)).returncode == 0
        result = admin("restore")
        assert result.returncode == 0, result.stderr
        assert client.get("/api/v1/session").status_code == 401
        assert client.post("/api/v1/session", json={"username": "new-researcher", "password": passwords["researcher"]}).status_code == 200


def test_operator_intake_requires_explicit_policy_and_readiness_tracks_recovery(deployment, tmp_path):
    home, path, passwords = deployment
    assert command("init", "--file", str(path)).returncode == 0
    source = dict(json.loads(Path("fixtures/F1.json").read_text()), evidence_id="operator-record",
                  source_id="operator-capture", issuer_id="example", item_id="0000000001-26-000001")
    record = tmp_path / "record.json"
    record.write_text(json.dumps(source))
    ingest = [sys.executable, "-m", "filinglens", "ingest", "--file", str(record)]
    assert subprocess.run(ingest, capture_output=True).returncode != 0
    manifest = json.loads(path.read_text())
    policy_account = next(a for a in manifest["accounts"] if a["role"] == "compliance")
    policy_file = tmp_path / "policy.json"
    policy_file.write_text(json.dumps({"source_id": "operator-capture", "changes": {
        "metadata": True, "excerpt": True, "retain": True, "index": True, "model": True, "embed": True}}))
    result = subprocess.run([sys.executable, "-m", "filinglens", "policy", "--file", str(policy_file),
        "--actor", "policy", "--password-file", policy_account["password_file"]], capture_output=True)
    assert result.returncode == 0
    assert subprocess.run(ingest, capture_output=True).returncode == 0
    with TestClient(create_app(), base_url="https://research.example.test") as client:
        assert client.get("/health/ready").status_code == 200
        session = client.post("/api/v1/session", json={"username": "researcher", "password": passwords["researcher"]}).json()
        client.headers["x-csrf-token"] = session["csrf_token"]
        result = client.post("/ui/queries", headers={"idempotency-key": "operator-label"}, json={
            "question": "What is the full-year revenue guidance?", "issuer_ids": ["example"],
            "as_of_utc": "2026-11-20T18:00:00Z", "display_timezone": "UTC", "source_types": ["8-K"]})
        assert result.status_code == 200
        assert "Recorded source data" in result.text and "Historical example data" not in result.text
        (home / "maintenance.flag").write_text("test-recovery-fence")
        assert client.get("/health/ready").status_code == 503
        assert client.get("/health/live").status_code == 200


def test_serving_entrypoint_uses_real_tls_and_health_checks_fail_after_shutdown(deployment, tmp_path, monkeypatch):
    import socket
    import ssl
    import time
    import httpx
    _, path, _ = deployment
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        port = reserved.getsockname()[1]
    origin = "https://127.0.0.1:" + str(port)
    monkeypatch.setenv("FILINGLENS_PUBLIC_URL", origin)
    monkeypatch.setenv("FILINGLENS_APP_PORT", str(port))
    tls = tmp_path / "tls"
    subprocess.run([sys.executable, "scripts/create_certificate.py", str(tls)], check=True, capture_output=True)
    for setting, name in [("FILINGLENS_TLS_CERT_FILE", "server.crt"), ("FILINGLENS_TLS_KEY_FILE", "server.key"),
                          ("FILINGLENS_APP_CA_FILE", "server.crt")]:
        monkeypatch.setenv(setting, str(tls / name))
    assert command("init", "--file", str(path)).returncode == 0
    process = subprocess.Popen([sys.executable, "-m", "filinglens.serve", "--host", "127.0.0.1"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        with httpx.Client(verify=ssl.create_default_context(cafile=str(tls / "server.crt")), timeout=2) as client:
            deadline = time.monotonic() + 25
            while True:
                try:
                    response = client.get(origin + "/health/live")
                    if response.status_code == 200: break
                except httpx.TransportError:
                    pass
                assert process.poll() is None and time.monotonic() < deadline, "TLS application did not start"
                time.sleep(0.1)
            assert "server" not in response.headers
            health = subprocess.run([sys.executable, "-m", "filinglens.serve", "health"], capture_output=True)
            assert health.returncode == 0
            assert client.get(origin + "/health/ready").status_code == 503
    finally:
        process.terminate()
        process.wait(timeout=20)
    assert subprocess.run([sys.executable, "-m", "filinglens.serve", "health"], capture_output=True).returncode != 0


@pytest.mark.parametrize("fault", [None, "nonce", "issuer", "audience", "expired", "signature", "unknown_subject"])
def test_oidc_validates_tokens_maps_only_configured_subjects_and_consumes_state(deployment, monkeypatch, tmp_path, fault):
    import time
    from urllib.parse import parse_qs, urlsplit
    import httpx2
    from authlib.integrations.httpx_client import AsyncOAuth2Client
    from joserfc import jwt
    from joserfc.jwk import RSAKey

    _, manifest_path, passwords = deployment
    issuer = "https://identity.example.test"
    for key, value in {"FILINGLENS_AUTH": "oidc", "FILINGLENS_OIDC_ISSUER": issuer,
                       "FILINGLENS_OIDC_CLIENT_ID": "filinglens-test"}.items():
        monkeypatch.setenv(key, value)
    for setting in ["FILINGLENS_OIDC_CLIENT_SECRET_FILE", "FILINGLENS_SESSION_KEY_FILE"]:
        path = tmp_path / setting.lower()
        path.write_text(secrets.token_urlsafe(32))
        monkeypatch.setenv(setting, str(path))
    manifest = json.loads(manifest_path.read_text())
    manifest["accounts"][0].update(oidc_subject="immutable-subject", oidc_issuer=issuer)
    manifest_path.write_text(json.dumps(manifest))
    result = command("init", "--file", str(manifest_path))
    assert result.returncode == 0, result.stderr
    signing_key = RSAKey.generate_key(2048, parameters={"kid": "test"})
    flow = {}

    async def provider_send(self, request, *args, **kwargs):
        path = request.url.path
        if path == "/.well-known/openid-configuration":
            payload = {"issuer": issuer, "authorization_endpoint": issuer + "/authorize",
                       "token_endpoint": issuer + "/token", "jwks_uri": issuer + "/jwks",
                       "id_token_signing_alg_values_supported": ["RS256"],
                       "response_types_supported": ["code"], "subject_types_supported": ["public"],
                       "code_challenge_methods_supported": ["S256"]}
        elif path == "/jwks":
            payload = {"keys": [signing_key.as_dict(private=False)]}
        elif path == "/token":
            assert parse_qs(request.content.decode())["code_verifier"]
            clock = int(time.time())
            claims = {"iss": issuer, "sub": "immutable-subject", "aud": "filinglens-test",
                      "iat": clock, "exp": clock + 60, "nonce": flow["nonce"], "role": "owner"}
            if fault == "nonce": claims["nonce"] = "wrong"
            if fault == "issuer": claims["iss"] = "https://wrong.invalid"
            if fault == "audience": claims["aud"] = "wrong-client"
            if fault == "expired": claims["exp"] = clock - 300
            if fault == "unknown_subject": claims["sub"] = "unknown-subject"
            key = RSAKey.generate_key(2048, parameters={"kid": "test"}) if fault == "signature" else signing_key
            payload = {"token_type": "Bearer", "access_token": "provider-token-never-persisted",
                       "id_token": jwt.encode({"alg": "RS256", "kid": "test"}, claims, key)}
        else:
            raise AssertionError("Unexpected external provider request")
        return httpx2.Response(200, json=payload, request=request)

    # Substitute only the external provider transport. Real state, PKCE and JWT verification remain active.
    monkeypatch.setattr(AsyncOAuth2Client, "send", provider_send)
    with TestClient(create_app(), base_url="https://research.example.test", follow_redirects=False) as client:
        page = client.get("/")
        assert "Sign in with your organization" in page.text and 'id="login-form"' not in page.text
        assert client.post("/api/v1/session", json={"username": "researcher", "password": passwords["researcher"]}).status_code == 403
        begin = client.get("/auth/login")
        assert begin.status_code == 302
        query = parse_qs(urlsplit(begin.headers["location"]).query)
        assert query["code_challenge_method"] == ["S256"]
        flow["nonce"] = query["nonce"][0]
        state = query["state"][0]
        cookie_before = client.cookies.get("filinglens_oidc")
        callback = client.get("/auth/callback", params={"state": state, "code": "one-time-provider-code"})
        if fault:
            assert callback.status_code == 401
            assert client.get("/api/v1/session").status_code == 401
        else:
            assert callback.status_code == 303 and callback.headers["location"] == "/"
            session = client.get("/api/v1/session").json()
            assert session["actor"]["id"] == "researcher" and session["actor"]["role"] == "analyst"
            assert "oidc_subject" not in session["actor"]
            client.cookies.set("filinglens_oidc", cookie_before, domain="research.example.test", path="/")
            assert client.get("/auth/callback", params={"state": state, "code": "one-time-provider-code"}).status_code == 401
            client.headers["x-csrf-token"] = session["csrf_token"]
            assert client.delete("/api/v1/session").status_code == 200
            assert client.get("/api/v1/session").status_code == 401
