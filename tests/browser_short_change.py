"""Verify the reported short question against the running HTTPS app in real browsers."""

import argparse, json, ssl
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser()
parser.add_argument("--runtime", type=Path, required=True)
args = parser.parse_args()
settings = json.loads((args.runtime / "environment.json").read_text())
credentials = json.loads(
    (Path(settings["FILINGLENS_HOME"]) / "credentials.json").read_text()
)
output = Path("evidence/followup-change-request")
output.mkdir(exist_ok=True)
rows = []
with sync_playwright() as playwright:
    for name, path in [
        ("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        ("Edge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ]:
        browser = playwright.chromium.launch(executable_path=path, headless=True)
        context = browser.new_context(
            ignore_https_errors=True, viewport={"width": 1280, "height": 1000}
        )
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto("https://127.0.0.1:8843")
        page.locator("#username").fill("analyst")
        page.locator("#password").fill(credentials["analyst"])
        page.locator("#login-form button").click()
        page.wait_for_url("**/ui/research")
        page.locator("#question").fill("What changed?")
        page.locator("#cutoff").fill("2026-06-01T09:40:00Z")
        page.locator("#run").click()
        expect(page.locator("#result-heading")).to_have_text("Partial")
        expect(page.locator("#results")).to_contain_text(
            "Comparison baseline not specified"
        )
        expect(page.locator("#results")).to_contain_text("Historical example data")
        expect(page.locator("#results")).to_contain_text("days since latest data")
        expect(page.locator("#results")).to_contain_text("Eligible sources disagree")
        assert page.locator('#results [data-evidence="F1"]').count() > 0
        assert page.locator('#results [data-evidence="N1"]').count() > 0
        page.locator("#result-heading").scroll_into_view_if_needed()
        page.screenshot(path=str(output / (name + "-short-question.png")))
        source = page.locator('#results [data-evidence="F1"]').first
        source.focus()
        page.keyboard.press("Enter")
        expect(page.locator("dialog")).to_be_visible()
        expect(page.locator("#evidence-content")).to_contain_text(
            "assuming timely renewal of the supply contract"
        )
        page.keyboard.press("Escape")
        assert source.evaluate("element=>element===document.activeElement")
        expect(page.locator("#question")).to_have_value("What changed?")
        assert not errors, errors
        rows.append(
            {
                "browser": name,
                "version": browser.version,
                "question": "What changed?",
                "status": "partial",
                "exact_evidence_modal": "passed",
                "focus_and_input_preservation": "passed",
                "historical_data_explanation": "passed",
                "javascript_errors": errors,
            }
        )
        browser.close()
(output / "browser.json").write_text(
    json.dumps(
        {
            "runs": rows,
            "verdict": "passed",
            "scope": "Real local HTTPS app with existing fixture data; no live-feed or human acceptance claim",
        },
        indent=2,
    )
)
print("Chrome and Edge short-question journeys passed")
