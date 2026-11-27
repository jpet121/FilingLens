"""Render pause/restoration controls in isolated real local application schemas.

Never pauses the user's running workspace, imports approval fixtures, or opens
an acceptance gate. Missing signed evidence must keep restoration blocked.
"""

import argparse
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import time
import uuid

import httpx
from playwright.sync_api import expect, sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--private-home", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    runtime = args.runtime.resolve()
    original = json.loads((runtime / "environment.json").read_text())
    private_home = args.private_home.resolve()
    assert private_home != Path(original["FILINGLENS_HOME"]).resolve()
    private_home.mkdir(parents=True, exist_ok=False)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tls = ssl.create_default_context(cafile=str(runtime / "tls/server.crt"))
    rows = []
    expect.set_options(timeout=20000)
    with sync_playwright() as playwright:
        for name, executable in [
            ("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            ("Edge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        ]:
            home = private_home / name.lower()
            schema = "fl_ui_gate_" + uuid.uuid4().hex[:16]
            environment = {**os.environ, **original, "FILINGLENS_HOME": str(home), "FILINGLENS_SCHEMA": schema, "FILINGLENS_WORKER_ENABLED": "0"}
            initialized = subprocess.run([sys.executable, "-m", "filinglens", "init"], cwd=repo, env=environment, capture_output=True)
            assert initialized.returncode == 0, "Isolated initialization failed"
            credentials = json.loads((home / "credentials.json").read_text())
            with socket.socket() as candidate:
                candidate.bind(("127.0.0.1", 0))
                port = candidate.getsockname()[1]
            assert port != 8843
            url = f"https://127.0.0.1:{port}"
            with (home / "server.log").open("w", encoding="utf-8") as log:
                server = subprocess.Popen([
                    sys.executable, "-m", "uvicorn", "filinglens.app:create_app", "--factory",
                    "--host", "127.0.0.1", "--port", str(port), "--no-access-log",
                    "--ssl-certfile", str(runtime / "tls/server.crt"), "--ssl-keyfile", str(runtime / "tls/server.key"),
                ], cwd=repo, env=environment, stdout=log, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                browser = None
                row = {"browser": name, "schema": schema, "isolated_from_main": True, "passed": False}
                stage = "isolated server startup"
                try:
                    with httpx.Client(verify=tls, timeout=2) as client:
                        for _ in range(100):
                            try:
                                if client.get(url).status_code == 200:
                                    break
                            except httpx.TransportError:
                                pass
                            time.sleep(.1)
                        else:
                            raise AssertionError("Isolated server did not become ready")
                    browser = playwright.chromium.launch(executable_path=executable, headless=True)
                    context = browser.new_context(ignore_https_errors=True, viewport={"width": 1440, "height": 1080})
                    page = context.new_page()
                    errors = []
                    pause_statuses = []
                    page.on("pageerror", lambda _: errors.append("script error"))
                    page.on("response", lambda response: pause_statuses.append(response.status) if response.url.endswith("/api/v1/ops/synthesis-control") else None)

                    def login(actor):
                        page.goto(url)
                        page.locator("#username").fill(actor)
                        page.locator("#password").fill(credentials[actor])
                        page.locator("#login-form button").click()
                        page.wait_for_url("**/ui/research")
                        page.locator("#operations").click()
                        expect(page.locator("#ops-panel")).to_be_visible()

                    stage = "operator pause"
                    login("operator")
                    reason = "Isolated UI pause and restoration-gate rehearsal"
                    page.locator("#pause-reason").fill(reason)
                    with page.expect_response(lambda response: response.url.endswith("/api/v1/ops/synthesis-control") and response.request.method == "PUT") as pending:
                        page.locator("#pause-synthesis").click()
                    assert pending.value.status == 200
                    assert pending.value.json()["state"] == "manual_pause"
                    # A control change deliberately fences old projections. Reload
                    # through the genuine UI and verify the durable state again.
                    page.reload()
                    page.locator("#operations").click()
                    expect(page.locator("#ops-panel")).to_contain_text("Synthesis: manual pause")
                    page.get_by_role("button", name="Sign out", exact=True).click()
                    expect(page.locator("#login-form")).to_be_visible()
                    stage = "owner evidence gate"
                    login("owner")
                    expect(page.get_by_role("heading", name="Owner restoration", exact=True)).to_be_visible()
                    assert page.locator("#question").count() == 0
                    expected_labels = ["Reproducer", "Adjacent boundaries", "Critical regression", "Rights checks", "Restored behavior"]
                    for label in expected_labels:
                        expect(page.get_by_label(label, exact=True)).to_be_visible()
                    attempts = []
                    page.on("request", lambda request: attempts.append(True) if request.url.endswith("/api/v1/ops/synthesis-restore") else None)
                    page.get_by_role("button", name="Restore verified scope", exact=True).click()
                    assert page.locator("#restore-form").evaluate("form => form.checkValidity()") is False
                    assert attempts == []
                    for width in (1440, 320):
                        page.set_viewport_size({"width": width, "height": 1080})
                        assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
                        page.evaluate((repo / "tests/vendor/axe-core/axe.min.js").read_text(encoding="utf-8"))
                        violations = page.evaluate("async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})).violations.map(item=>item.id)")
                        assert violations == []
                        page.screenshot(path=str(args.output.parent / f"gate-{name.lower()}-{width}.png"))
                    assert errors == []
                    row.update(passed=True, version=browser.version, operator_pause=True, owner_required_evidence=True, restore_requests_without_evidence=0, axe_violations=[], reflow_320=True)
                    context.close()
                except Exception as error:
                    row.update(stage=stage, failure_type=type(error).__name__)
                    diagnostic = str(error)
                    for password in credentials.values():
                        diagnostic = diagnostic.replace(password, "<redacted>")
                    row["diagnostic"] = diagnostic[:1800]
                    if stage != "isolated server startup":
                        row["pause_statuses"] = pause_statuses
                        row["error_visible"] = page.locator("#error-summary").is_visible()
                        row["ops_visible"] = page.locator("#ops-panel").is_visible()
                        if page.locator("#logout").count():
                            page.screenshot(path=str(args.output.parent / f"gate-{name.lower()}-failure.png"))
                finally:
                    if browser:
                        browser.close()
                    # This PID and its descendants belong exclusively to this test.
                    if server.poll() is None:
                        subprocess.run(["taskkill", "/PID", str(server.pid), "/T", "/F"], capture_output=True)
                        server.wait(timeout=10)
                    rows.append(row)
                    print(f"{name}: {'PASS' if row['passed'] else 'FAIL'}", flush=True)
    args.output.write_text(json.dumps({
        "scope": "Isolated actual PostgreSQL/HTTPS operator and owner UI; no signed approval fabricated, main workspace never paused, no acceptance/release gate opened",
        "passed": sum(row["passed"] for row in rows), "failed": sum(not row["passed"] for row in rows), "runs": rows,
    }, indent=2), encoding="utf-8")
    raise SystemExit(1 if any(not row["passed"] for row in rows) else 0)


if __name__ == "__main__":
    main()
