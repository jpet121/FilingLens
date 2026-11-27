"""Sign out stays unavailable until the real page action handler is ready."""

import argparse
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--runtime", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
environment = json.loads((args.runtime / "environment.json").read_text())
credentials = json.loads((Path(environment["FILINGLENS_HOME"]) / "credentials.json").read_text())
rows = []
with sync_playwright() as playwright:
    for name, executable in [
        ("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        ("Edge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ]:
        browser = playwright.chromium.launch(executable_path=executable, headless=True)
        for actor in ("operator", "analyst"):
            context = browser.new_context(ignore_https_errors=True)
            page = context.new_page()
            held = []
            row = {"browser": name, "version": browser.version, "actor": actor, "passed": False}
            try:
                page.goto("https://127.0.0.1:8843")
                page.locator("#username").fill(actor)
                page.locator("#password").fill(credentials[actor])
                page.locator("#login-form button").click()
                page.wait_for_url("**/ui/research")
                page.wait_for_load_state("load")
                # Hold the actual asset request, without replacing its contents.
                page.route("**/static/desk.js", lambda route: held.append(route))
                page.goto("https://127.0.0.1:8843/ui/research", wait_until="commit")
                logout = page.get_by_role("button", name="Sign out", exact=True)
                expect(logout).to_be_visible()
                for _ in range(100):
                    if held:
                        break
                    page.wait_for_timeout(50)
                assert held
                row["disabled_before_action_script"] = logout.is_disabled()
                assert logout.is_disabled(), "Sign out is clickable before its handler can run"
                held.pop().continue_()
                expect(logout).to_be_enabled()
                with page.expect_response(lambda response: response.url.endswith("/api/v1/session") and response.request.method == "DELETE") as pending:
                    logout.click()
                row["delete_status"] = pending.value.status
                assert pending.value.status == 200
                expect(page.locator("#login-form")).to_be_visible()
                row["passed"] = True
            except Exception as error:
                row["failure_type"] = type(error).__name__
            finally:
                for route in held:
                    route.abort()
                rows.append(row)
                context.close()
                print(f"{name}/{actor}: {'PASS' if row['passed'] else 'FAIL'}", flush=True)
        browser.close()
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps({
    "scenario": "Sign out is disabled until its actual action script arrives",
    "passed": sum(row["passed"] for row in rows),
    "failed": sum(not row["passed"] for row in rows), "runs": rows,
}, indent=2), encoding="utf-8")
raise SystemExit(1 if any(not row["passed"] for row in rows) else 0)
