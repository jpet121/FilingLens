"""Real installed Chrome/Edge: both completion fields, follow-ups, strict fallback, axe."""

import argparse
import json
import re
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

expect.set_options(timeout=20000)
parser = argparse.ArgumentParser()
parser.add_argument("--runtime", type=Path, required=True)
parser.add_argument("--url", default="https://127.0.0.1:8843")
parser.add_argument("--smoke", action="store_true")
parser.add_argument("--script-override", type=Path)
parser.add_argument("--style-override", type=Path)
parser.add_argument("--actors", nargs="+")
parser.add_argument("--output", type=Path, default=Path("evidence/semantic-search/browser"))
args = parser.parse_args()
settings = json.loads((args.runtime / "environment.json").read_text())
credentials = json.loads(
    (Path(settings["FILINGLENS_HOME"]) / "credentials.json").read_text()
)
output = args.output
output.mkdir(parents=True, exist_ok=True)
rows = []
with sync_playwright() as playwright:
    for name, executable in [
        ("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        ("Edge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ]:
        if args.smoke and name != "Chrome":
            continue
        browser = playwright.chromium.launch(executable_path=executable, headless=True)
        for identity in args.actors or (
            ["analyst"] if args.smoke else sorted(credentials)
        ):
            context = browser.new_context(
                ignore_https_errors=True, viewport={"width": 1280, "height": 1000}
            )
            page = context.new_page()
            if args.style_override:
                page.route(
                    "**/static/desk.css",
                    lambda route: route.fulfill(
                        path=str(args.style_override), content_type="text/css"
                    ),
                )
            if args.script_override:
                page.route(
                    "**/static/desk.js",
                    lambda route: route.fulfill(
                        path=str(args.script_override), content_type="text/javascript"
                    ),
                )
            errors = []
            query_requests, query_responses, fence_failures = [], [], []

            def observe_request(request):
                if request.url.endswith("/ui/queries"):
                    body = request.post_data_json
                    query_requests.append(
                        {
                            "has_context": bool(body.get("context_query_id")),
                            "question_length": len(body.get("question", "")),
                        }
                    )

            def observe_response(response):
                if response.url.endswith("/ui/queries"):
                    query_responses.append({"http_status": response.status})
                if response.url.endswith("/api/v1/fence") and response.status != 200:
                    fence_failures.append(response.status)

            page.on("request", observe_request)
            page.on("response", observe_response)
            page.on("pageerror", lambda _: errors.append("browser script error"))
            stage = "login"
            row = {"browser": name, "version": browser.version, "actor_id": identity}
            try:
                page.goto(args.url)
                page.locator("#username").fill(identity)
                page.locator("#password").fill(credentials[identity])
                page.locator("#login-form button").click()
                page.wait_for_url("**/ui/research")
                if identity in ("operator", "compliance", "owner"):
                    assert page.locator("#question").count() == 0
                    assert page.locator("#issuer-alias").count() == 0
                else:
                    issuer = "cedar" if identity == "outsider" else "alder"
                    stage = "predictive question"
                    page.locator("#sources").select_option("8-K")
                    page.locator("#question").fill("where are sal")
                    first = page.locator("#question-suggestions button").first
                    expect(first).to_be_visible()
                    page.locator("#question").press("Alt+ArrowDown")
                    expect(first).to_be_focused()
                    page.keyboard.press("Escape")
                    expect(page.locator("#question")).to_be_focused()
                    expect(page.locator("#question-suggestions")).to_be_hidden()
                    page.locator("#question").fill("where are sale")
                    page.locator("#question-suggestions button").first.click()
                    assert "guidance" in page.locator("#question").input_value().lower()
                    assert page.locator("#results [data-query-id]").count() == 0
                    stage = "predictive issuer"
                    page.locator("#issuer-alias").fill(
                        "Cedar" if issuer == "cedar" else "Aldar Systms"
                    )
                    candidate = page.locator("#issuer-suggestions button").first
                    expect(candidate).to_be_visible()
                    page.locator("#issuer-alias").press("Alt+ArrowDown")
                    expect(candidate).to_be_focused()
                    page.keyboard.press("Enter")
                    assert page.locator("#issuers").input_value() == issuer
                    stage = "typo direct answer"
                    page.locator("#question").fill("revnue guidnce?")
                    expect(
                        page.locator("#question-suggestions button").first
                    ).to_be_visible()
                    before = page.locator("#run").evaluate(
                        "e => e.getBoundingClientRect().top + window.scrollY"
                    )
                    page.locator("#question").press("Escape")
                    after = page.locator("#run").evaluate(
                        "e => e.getBoundingClientRect().top + window.scrollY"
                    )
                    assert (
                        abs(before - after) <= 1
                    ), "Closing suggestions moved the research action"
                    page.locator("#question").fill("revnue guidnce?")
                    expect(
                        page.locator("#question-suggestions button").first
                    ).to_be_visible()
                    page.locator("#run").click(delay=100)
                    expect(page.locator("#result-heading")).to_have_text("Answered")
                    expect(page.locator("#results")).to_contain_text("revnue → revenue")
                    expect(page.locator("#results")).to_contain_text(
                        "assuming timely renewal"
                    )
                    stage = "late response after filter change"
                    page.evaluate("""() => {
                      window.originalFetch = window.fetch;
                      window.fetch = async (...args) => {
                        const response = await window.originalFetch(...args);
                        if (args[0] === '/ui/queries') {
                          window.delayedResearch = response;
                          await new Promise(resolve => { window.releaseResearch = resolve; });
                        }
                        return response;
                      };
                    }""")
                    page.locator("#run").click(delay=100)
                    for _ in range(400):
                        if page.evaluate("() => window.delayedResearch !== undefined"):
                            break
                        page.wait_for_timeout(50)
                    assert page.evaluate("() => window.delayedResearch !== undefined")
                    page.locator("#sources").select_option("10-Q")
                    page.evaluate(
                        "() => { window.releaseResearch(); window.fetch = window.originalFetch; }"
                    )
                    expect(page.locator("#run")).to_be_enabled()
                    expect(page.locator("#results [data-query-id]")).to_have_count(0)
                    stage = "financial follow-up"
                    page.locator("#sources").select_option("10-Q")
                    page.locator("#question").fill(
                        "Compare Q2 2026 revenue year over year"
                    )
                    stage = "financial initial answer"
                    page.locator("#run").click(delay=100)
                    expect(page.locator("#result-heading")).to_have_text("Answered")
                    page.locator("#question").fill("how much did it go up?")
                    page.locator("#run").click(delay=100)
                    stage = "financial context notice"
                    expect(page.locator("#results")).to_contain_text(
                        "Using your previous research context"
                    )
                    expect(page.locator("#result-heading")).to_have_text("Answered")
                    stage = "explicit prior-year follow-up"
                    page.locator("#question").fill("what about 2025?")
                    page.locator("#run").click(delay=100)
                    expect(page.locator("#results")).to_contain_text("33.33%")
                    expect(page.locator("#result-heading")).to_have_text("Answered")
                    stage = "strict fallback"
                    page.locator("#question").fill(
                        '"xzqv992_unindexed_string" guidance'
                    )
                    page.locator("#run").click(delay=100)
                    expect(page.locator("#result-heading")).to_have_text("Abstained")
                    expect(page.locator("#results")).to_contain_text(
                        "did not match eligible documents"
                    )
                    assert page.locator("#results [data-evidence]").count() == 0
                    stage = "ambiguity and reset"
                    page.get_by_role("button", name="Reset", exact=True).click()
                    page.locator("#question").fill("numbers?")
                    page.locator("#run").click(delay=100)
                    expect(page.locator("#result-heading")).to_have_text("Clarify")
                    page.locator("[data-complete-question]").first.click()
                    expect(page.locator("#question")).to_have_value(
                        "What is full-year revenue guidance?"
                    )
                    page.get_by_role("button", name="Reset", exact=True).click()
                    assert page.locator("#results [data-query-id]").count() == 0
                    if identity == "analyst":
                        stage = "narrow prediction controls"
                        page.set_viewport_size({"width": 320, "height": 900})
                        page.locator("#question").fill("where are sal")
                        expect(
                            page.locator("#question-suggestions button").first
                        ).to_be_visible()
                        assert page.evaluate(
                            "() => document.documentElement.scrollWidth <= innerWidth + 1"
                        )
                        page.locator("#question").press("Alt+ArrowDown")
                        expect(
                            page.locator("#question-suggestions button").first
                        ).to_be_focused()
                        page.keyboard.press("Escape")
                        expect(page.locator("#question")).to_be_focused()
                        page.screenshot(
                            path=str(output / (name.lower() + "-narrow.png")),
                            full_page=True,
                        )
                        page.set_viewport_size({"width": 1280, "height": 1000})
                        page.locator("#question").fill("")
                stage = "accessibility"
                page.evaluate(
                    Path("tests/vendor/axe-core/axe.min.js").read_text(encoding="utf-8")
                )
                violations = page.evaluate(
                    "async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})).violations.map(x=>({id:x.id,impact:x.impact,nodes:x.nodes.map(n=>n.target)}))"
                )
                assert violations == [], str(violations)
                row["axe_violations"] = violations
                assert errors == []
                row.update(
                    passed=True,
                    checks=(
                        "prediction keyboard/escape/selection, scoped issuer, disclosed typo, grounded answer, follow-up, strict empty, clarification/reset, axe, no script errors"
                        if identity not in ("operator", "compliance", "owner")
                        else "no research fields; axe; no script errors"
                    ),
                )
                if identity == "analyst":
                    page.screenshot(
                        path=str(output / (name.lower() + ".png")), full_page=True
                    )
            except Exception as error:
                row.update(passed=False, stage=stage, failure=type(error).__name__)
                if stage != "login":
                    heading = page.locator("#result-heading")
                    row["observed_outcome"] = (
                        heading.inner_text().strip() if heading.count() else "cleared"
                    )
                    row["error_visible"] = page.locator("#error-summary").is_visible()
                row["query_requests"] = query_requests
                row["query_responses"] = query_responses
                row["fence_failures"] = fence_failures
                # Never persist raw browser exception text or authentication screenshots.
            finally:
                rows.append(row)
                context.close()
        browser.close()
(
    output
    / (
        "smoke.json"
        if args.smoke
        else "selected-actors.json" if args.actors else "results.json"
    )
).write_text(json.dumps(rows, indent=2))
print(
    json.dumps(
        {
            "passed": sum(row["passed"] for row in rows),
            "failed": sum(not row["passed"] for row in rows),
            "rows": rows,
        }
    )
)
raise SystemExit(1 if any(not row["passed"] for row in rows) else 0)
