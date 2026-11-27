"""Sign-out must await real CSRF initialization even on a slow page load."""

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
            # Delay delivery of the actual session GET response. Authentication,
            # authorization and DELETE all use the unmodified running application.
            page.add_init_script("""
                const realFetch = window.fetch;
                window.fetch = async (...args) => {
                  const response = await realFetch(...args);
                  if (args[0] === '/api/v1/session' && args[1]?.method === 'GET') {
                    window.sessionResponseReady = true;
                    await new Promise(resolve => { window.releaseSessionResponse = resolve; });
                  }
                  return response;
                };
            """)
            deletes = []
            responses = []
            page.on("request", lambda request: deletes.append(True) if request.url.endswith("/api/v1/session") and request.method == "DELETE" else None)
            page.on("response", lambda response: responses.append(response.status) if response.url.endswith("/api/v1/session") and response.request.method == "DELETE" else None)
            row = {"browser": name, "actor": actor, "passed": False}
            stage = "login"
            try:
                page.goto("https://127.0.0.1:8843")
                page.locator("#username").fill(actor)
                page.locator("#password").fill(credentials[actor])
                page.locator("#login-form button").click()
                page.wait_for_url("**/ui/research")
                stage = "hold session response"
                for _ in range(200):
                    if page.evaluate("() => window.sessionResponseReady === true"):
                        break
                    page.wait_for_timeout(50)
                assert page.evaluate("() => window.sessionResponseReady === true")
                stage = "sign out while session response held"
                page.get_by_role("button", name="Sign out", exact=True).click()
                page.wait_for_timeout(300)
                assert deletes == [], "Sign-out sent before the session CSRF response was available"
                page.evaluate("window.releaseSessionResponse()")
                expect(page.locator("#login-form")).to_be_visible()
                assert responses == [200]
                row["passed"] = True
            except Exception as error:
                row["failure_type"] = type(error).__name__
                row["stage"] = stage
            finally:
                row["delete_count"] = len(deletes)
                row["delete_statuses"] = responses
                rows.append(row)
                context.close()
                print(f"{name}/{actor}: {'PASS' if row['passed'] else 'FAIL'}", flush=True)
        browser.close()
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps({
    "scenario": "Sign out before the real session GET is delivered",
    "passed": sum(row["passed"] for row in rows),
    "failed": sum(not row["passed"] for row in rows), "runs": rows,
}, indent=2), encoding="utf-8")
raise SystemExit(1 if any(not row["passed"] for row in rows) else 0)
