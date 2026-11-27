"""Rehearse every local demo account in installed Chrome and Edge."""

import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

# The accepted request budget is 15 seconds; correctness assertions must allow it.
# Endpoint deadline/performance checks remain in the HTTP regression suite.
expect.set_options(timeout=20000)

parser = argparse.ArgumentParser()
parser.add_argument("--runtime", type=Path, required=True)
parser.add_argument("--output", type=Path, default=Path("evidence/demo/browser"))
args = parser.parse_args()
settings = json.loads((args.runtime / "environment.json").read_text())
credentials = json.loads(
    (Path(settings["FILINGLENS_HOME"]) / "credentials.json").read_text()
)
corpus = json.loads(Path("fixtures/demo/corpus.json").read_text(encoding="utf-8"))
output = args.output
output.mkdir(parents=True, exist_ok=True)
rows = []
with sync_playwright() as playwright:
    for name, executable in [
        ("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        ("Edge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ]:
        browser = playwright.chromium.launch(executable_path=executable, headless=True)
        for identity in sorted(credentials):
            context = browser.new_context(
                ignore_https_errors=True,
                viewport={"width": 1280, "height": 1000},
                permissions=["clipboard-read", "clipboard-write"],
            )
            page = context.new_page()
            page.set_default_timeout(30000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            row = {"browser": name, "version": browser.version, "actor_id": identity}
            stage = "login"
            try:
                page.goto("https://127.0.0.1:8843")
                page.locator("#username").fill(identity)
                page.locator("#password").fill(credentials[identity])
                page.locator("#login-form button").click()
                page.wait_for_url("**/ui/research")
                stage = "guide"
                page.get_by_role("link", name="Demo guide", exact=True).click()
                page.wait_for_load_state("load")
                expect(
                    page.get_by_role("heading", name="Demo guide", exact=True)
                ).to_be_visible()
                research = (
                    identity.startswith("analyst")
                    or identity.startswith("supervisor")
                    or identity == "outsider"
                )
                if research:
                    assert page.locator(".demo-recipe").count() == 13
                    copy = page.get_by_role("button", name="Copy phrase").first
                    expect(copy).to_be_enabled()
                    copy.focus()
                    page.keyboard.press("Enter")
                    expect(page.locator("#copy-status")).to_contain_text(
                        "Phrase copied"
                    )
                    assert (
                        page.evaluate("navigator.clipboard.readText()")
                        == "What is 2026 full-year revenue guidance?"
                    )
                    draft = page.get_by_role(
                        "link", name=f"Demo Draft · {identity} · draft", exact=True
                    )
                    draft.click()
                    page.wait_for_load_state("load")
                    stage = "prepared-brief"
                    expect(page.locator("#brief-heading")).to_be_visible()
                    stage = "prepared-brief-state"
                    expect(page.locator("#secondary .brief")).to_have_attribute(
                        "data-state", "draft"
                    )
                    page.goto("https://127.0.0.1:8843/ui/research")
                    stage = "issuer-options"
                    issuers = [
                        item
                        for item in page.locator("#issuers option").evaluate_all(
                            "options=>options.map(x=>x.value)"
                        )
                        if item in ["alder", "alpine", "cedar"]
                    ]
                    assert issuers == (
                        ["cedar"] if identity == "outsider" else ["alder", "alpine"]
                    )
                    recipes = (
                        corpus["recipes"]
                        if identity == "analyst"
                        else [corpus["recipes"][0], corpus["recipes"][2]]
                    )
                    for issuer in issuers if identity == "analyst" else issuers[:1]:
                        for recipe in recipes:
                            stage = issuer + "/" + recipe["id"]
                            page.locator("#issuers").select_option(issuer)
                            page.locator("#question").fill(recipe["question"])
                            page.locator("#cutoff").fill(recipe["as_of_utc"])
                            filters = list(
                                dict.fromkeys(
                                    value.replace("/A", "")
                                    for value in recipe["source_types"]
                                )
                            )
                            page.locator("#sources").select_option(filters)
                            page.locator("#run").click()
                            expect(page.locator("#result-heading")).to_have_text(
                                recipe["expected_status"].title()
                            )
                            assert page.locator("#results [data-evidence]").count() > 0
                            expect(page.locator("#results")).not_to_contain_text(
                                "No eligible matching evidence."
                            )
                            if recipe.get("percent_change"):
                                expect(page.locator("#results")).to_contain_text(
                                    recipe["percent_change"] + "%"
                                )
                    source = page.locator("#results [data-evidence]").first
                    source.focus()
                    page.keyboard.press("Enter")
                    expect(page.locator("dialog")).to_be_visible()
                    page.keyboard.press("Escape")
                    assert source.evaluate("element=>element===document.activeElement")
                    row["queries"] = len(recipes) * (
                        len(issuers) if identity == "analyst" else 1
                    )
                    if identity.startswith("supervisor"):
                        page.locator("#review-queue").click()
                        expect(page.locator("#secondary")).to_contain_text("submitted")
                else:
                    stage = "administration"
                    assert page.locator(".demo-recipe").count() == 0
                    page.get_by_role("link", name="Return to workspace").click()
                    page.wait_for_load_state("load")
                    page.locator("#operations").click()
                    expect(page.locator("#ops-panel")).to_contain_text("quarantined")
                    if identity in ["compliance", "owner"]:
                        page.locator("#evaluations").click()
                        expect(page.locator("#secondary")).to_contain_text("EV-06")
                        page.locator("#audit").click()
                        expect(page.locator("#secondary")).to_contain_text(
                            "demo_workflows_prepared"
                        )
                assert not errors, errors
                expect(page.locator("#error-summary")).to_be_hidden()
                page.goto("https://127.0.0.1:8843/ui/demo-guide")
                stage = "guide-accessibility"
                page.set_viewport_size({"width": 320, "height": 800})
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                ), "Guide has horizontal overflow"
                page.evaluate(
                    Path("tests/vendor/axe-core/axe.min.js").read_text(encoding="utf-8")
                )
                scan = page.evaluate(
                    "async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})"
                )
                violations = [item["id"] for item in scan["violations"]]
                assert not violations, violations
                row.update(
                    verdict="passed",
                    guide_320px="passed",
                    axe_violations=violations,
                    javascript_error_count=len(errors),
                )
                if identity in ["analyst", "operator"]:
                    page.screenshot(
                        path=str(output / f"{name}-{identity}-guide.png"),
                        full_page=True,
                    )
            except Exception as error:
                # Playwright action call logs can echo filled passwords. Never serialize them.
                row.update(
                    verdict="failed", failure_type=type(error).__name__, stage=stage
                )
            finally:
                rows.append(row)
                print(name + " / " + identity + ": " + row["verdict"], flush=True)
                context.close()
        browser.close()
report = {
    "verdict": (
        "passed" if all(row["verdict"] == "passed" for row in rows) else "failed"
    ),
    "runs": rows,
    "scope": "Local fictional rehearsal in native browsers; automated checks are not human accessibility or application acceptance.",
}
(output / "results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
raise SystemExit(0 if report["verdict"] == "passed" else 1)
