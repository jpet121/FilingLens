"""Verify operator-profile UI and actual HTTPS OIDC protocol in real browsers."""

import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import ssl
import subprocess
import sys
import time
import uuid

import httpx
from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parent.parent


def free_port():
    with socket.socket() as reserved:
        reserved.bind(("127.0.0.1", 0))
        return reserved.getsockname()[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--private-home", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    private = args.private_home.resolve()
    if private.is_relative_to(ROOT) or private.exists():
        raise RuntimeError("Use a new private test directory outside the source tree")
    private.mkdir(parents=True, mode=0o700)
    base = json.loads((args.runtime / "environment.json").read_text())
    app_port, identity_port = free_port(), free_port()
    origin = "https://127.0.0.1:" + str(app_port)
    issuer = "https://localhost:" + str(identity_port)
    tls = private / "tls"
    subprocess.run([sys.executable, str(ROOT / "scripts/create_certificate.py"), str(tls)], check=True, capture_output=True)
    client_secret = secrets.token_urlsafe(32)
    (private / "client-secret").write_text(client_secret)
    (private / "session-key").write_text(secrets.token_urlsafe(32))
    (private / "provider.json").write_text(json.dumps({"issuer": issuer, "origin": origin, "client_secret": client_secret}))
    (private / "selected-subject").write_text("researcher")
    env = {**os.environ, **base, "FILINGLENS_MODE": "production", "FILINGLENS_HOME": str(private / "data"),
        "FILINGLENS_DSN": base["FILINGLENS_TEST_DSN"], "FILINGLENS_SCHEMA": "fl_browser_" + uuid.uuid4().hex,
        "FILINGLENS_PUBLIC_URL": origin, "FILINGLENS_APP_PORT": str(app_port), "FILINGLENS_WORKER_ENABLED": "0",
        "FILINGLENS_AUTH": "oidc", "FILINGLENS_OIDC_ISSUER": issuer, "FILINGLENS_OIDC_CLIENT_ID": "filinglens-browser-check",
        "FILINGLENS_OIDC_CLIENT_SECRET_FILE": str(private / "client-secret"), "FILINGLENS_SESSION_KEY_FILE": str(private / "session-key"),
        "FILINGLENS_OIDC_CA_FILE": str(tls / "server.crt"), "FILINGLENS_TLS_CERT_FILE": str(tls / "server.crt"),
        "FILINGLENS_TLS_KEY_FILE": str(tls / "server.key"), "FILINGLENS_APP_CA_FILE": str(tls / "server.crt")}
    accounts = []
    roster = [("researcher", "analyst"), ("reviewer", "supervisor"), ("ops", "operator"),
              ("policy", "compliance"), ("sponsor", "owner"), ("unentitled", "analyst")]
    for name, role in roster:
        password = private / (name + ".password")
        password.write_text(secrets.token_urlsafe(24))
        accounts.append({"id": name, "role": role, "scope": "desk", "password_file": str(password), "oidc_issuer": issuer, "oidc_subject": name})
    manifest = {"accounts": accounts, "universe": {
        "issuers": [{"issuer_id": "example", "cik": "0000000001", "legal_name": "Operator Browser Test"}],
        "aliases": [{"issuer_id": "example", "alias": "0000000001", "effective_from": "2000-01-01T00:00:00Z", "effective_until": None}],
        "grants": {"researcher": ["example"], "reviewer": ["example"]}}, "source_ids": ["operator-capture"]}
    (private / "operator.json").write_text(json.dumps(manifest))

    def cli(*arguments):
        result = subprocess.run([sys.executable, "-m", *arguments], cwd=ROOT, env=env, text=True, capture_output=True)
        if result.returncode:
            raise RuntimeError("Operator test CLI failed")
        return result

    cli("filinglens.deploy", "init", "--file", str(private / "operator.json"))
    (private / "policy.json").write_text(json.dumps({"source_id": "operator-capture", "changes": {
        "metadata": True, "excerpt": True, "index": True, "retain": True, "model": True, "embed": True}}))
    cli("filinglens", "policy", "--actor", "policy", "--password-file", str(private / "policy.password"), "--file", str(private / "policy.json"))
    source = dict(json.loads((ROOT / "fixtures/F1.json").read_text()), evidence_id="browser-record", source_id="operator-capture",
                  issuer_id="example", item_id="0000000001-26-000001")
    (private / "record.json").write_text(json.dumps(source))
    cli("filinglens", "ingest", "--file", str(private / "record.json"))
    children = []
    rows = []
    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        for name, command, environment in [
            ("identity", ["uvicorn", "tests.oidc_provider_fixture:create_app", "--factory", "--host", "127.0.0.1", "--port", str(identity_port), "--no-access-log", "--ssl-certfile", str(tls / "server.crt"), "--ssl-keyfile", str(tls / "server.key")],
             {**os.environ, "FILINGLENS_TEST_IDENTITY_HOME": str(private)}),
            ("application", ["filinglens.serve", "--host", "127.0.0.1"], env),
        ]:
            with (private / (name + ".log")).open("w") as log:
                children.append(subprocess.Popen([sys.executable, "-m", *command], cwd=ROOT, env=environment,
                    stdout=log, stderr=log, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)))
        tls_context = ssl.create_default_context(cafile=str(tls / "server.crt"))
        with httpx.Client(verify=tls_context, timeout=3, trust_env=False) as client:
            for target in [issuer + "/.well-known/openid-configuration", origin + "/health/ready"]:
                deadline = time.monotonic() + 40
                while True:
                    try:
                        if client.get(target).status_code == 200: break
                    except httpx.TransportError:
                        pass
                    if any(child.poll() is not None for child in children) or time.monotonic() >= deadline:
                        raise RuntimeError("Owned HTTPS test service did not start")
                    time.sleep(0.2)
        expect.set_options(timeout=20000)
        with sync_playwright() as playwright:
            for browser_name, executable in [("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
                                             ("Edge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")]:
                browser = playwright.chromium.launch(executable_path=executable, headless=True)
                for actor, role in roster:
                    row = {"browser": browser_name, "actor": actor, "role": role, "passed": False}
                    context = browser.new_context(ignore_https_errors=True, viewport={"width": 1280, "height": 1000})
                    page = context.new_page()
                    errors = []
                    page.on("pageerror", lambda _: errors.append("script error"))
                    try:
                        (private / "selected-subject").write_text(actor)
                        page.goto(origin, wait_until="networkidle")
                        expect(page.locator("#login-form")).to_have_count(0)
                        page.get_by_role("link", name="Sign in with your organization").click()
                        expect(page.locator(".identity-name")).to_have_text(actor)
                        expect(page.get_by_role("link", name="Demo guide", exact=True)).to_have_count(0)
                        if actor in {"researcher", "reviewer"}:
                            page.locator("#cutoff").fill("2026-11-20T18:00:00Z")
                            page.locator("#sources").select_option("8-K")
                            page.locator("#question").fill("revnue guidnce?")
                            page.get_by_role("button", name="Run research", exact=True).click()
                            expect(page.locator("#result-heading")).to_have_text("Answered")
                            expect(page.locator(".historical-label")).to_contain_text("Recorded source data")
                            expect(page.locator("#results")).to_contain_text("assuming timely renewal")
                            citation = page.get_by_role("button", name="Inspect browser-record", exact=True).first
                            citation.click()
                            expect(page.locator("#evidence-dialog")).to_be_visible()
                            page.keyboard.press("Escape")
                            expect(page.locator("#evidence-dialog")).not_to_be_visible()
                        elif actor == "unentitled":
                            expect(page.locator("#issuers option")).to_have_count(0)
                            response = context.request.get(origin + "/api/v1/passages/browser-record")
                            assert response.status == 403 and "assuming timely renewal" not in response.text()
                        else:
                            expect(page.locator("#question")).to_have_count(0)
                            page.get_by_role("button", name="Operations", exact=True).click()
                            expect(page.locator("#secondary")).not_to_be_empty()
                        page.evaluate((ROOT / "tests/vendor/axe-core/axe.min.js").read_text(encoding="utf-8"))
                        violations = page.evaluate("async () => (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})).violations.map(v=>v.id)")
                        assert violations == [] and errors == []
                        expect(page.get_by_role("button", name="Sign out", exact=True)).to_be_enabled()
                        page.get_by_role("button", name="Sign out", exact=True).click()
                        expect(page.get_by_role("link", name="Sign in with your organization")).to_be_visible()
                        row.update(passed=True, javascript_errors=0, axe_violations=[], actual_https_oidc=True)
                    except Exception as failure:
                        row["failure_category"] = type(failure).__name__
                    finally:
                        context.close()
                    rows.append(row)
                browser.close()
    finally:
        for child in children:
            if child.poll() is None: child.terminate()
        for child in children:
            try: child.wait(timeout=15)
            except subprocess.TimeoutExpired: child.kill(); child.wait(timeout=10)
        result = {"scope": "Real browsers, real HTTPS app/provider protocol fixtures and PostgreSQL; not a live tenant acceptance",
                  "passed": sum(row["passed"] for row in rows), "failed": sum(not row["passed"] for row in rows),
                  "owned_test_servers_stopped": all(child.poll() is not None for child in children), "rows": rows}
        args.output.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps({k: v for k, v in result.items() if k != "rows"}))
    if len(rows) != 12 or result["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
