"""Native Chrome/Edge tasks against an already-running local HTTPS application.

python tests/browser_journeys.py --url https://127.0.0.1:8843 --credentials PATH --profiles PATH
"""

import argparse
import json
import math
from pathlib import Path
import platform
import time
import uuid

from playwright.sync_api import sync_playwright, expect

# Correctness waits allow the accepted 15-second request budget plus rendering.
# Dedicated HTTP deadlines and operating thresholds remain independently checked.
expect.set_options(timeout=20000)


def tab_to(page, selector):
    for _ in range(160):
        if page.locator(selector).evaluate(
            "(element)=>element===document.activeElement"
        ):
            return
        page.keyboard.press("Tab")
    raise AssertionError("Keyboard cannot reach " + selector)


def activate(page, selector):
    tab_to(page, selector)
    page.keyboard.press("Enter")


def type_field(page, selector, value):
    tab_to(page, selector)
    page.keyboard.press("Control+A")
    page.keyboard.insert_text(value)


def sign_in(page, url, credentials, actor):
    page.goto(url)
    type_field(page, "#username", actor)
    type_field(page, "#password", credentials[actor])
    page.keyboard.press("Enter")
    page.wait_for_url("**/ui/research")


def run_variant(playwright, browser_path, name, zoom, args, credentials, output):
    profile = args.profiles / (name + "-" + str(zoom) + "-" + uuid.uuid4().hex)
    (profile / "Default").mkdir(parents=True)
    # Chromium source: default partition's zoom dictionary key is "x".
    (profile / "Default/Preferences").write_text(
        json.dumps(
            {"partition": {"default_zoom_level": {"x": math.log(zoom) / math.log(1.2)}}}
        )
    )
    context = playwright.chromium.launch_persistent_context(
        str(profile.resolve()),
        executable_path=str(browser_path),
        headless=True,
        viewport=None,
        ignore_https_errors=True,
        args=["--window-size=1280,1000"],
    )
    page = context.pages[0]
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    record = {
        "browser": name,
        "zoom": zoom,
        "keyboard_task": "running",
        "host": platform.platform(),
        "stage": "sign-in",
    }
    try:
        sign_in(page, args.url, credentials, "analyst")
        metrics = page.evaluate(
            "({inner_width:innerWidth,outer_width:outerWidth,device_pixel_ratio:devicePixelRatio,visual_scale:visualViewport.scale})"
        )
        assert abs(metrics["device_pixel_ratio"] - zoom) < 0.01, metrics
        record["zoom_metrics"] = metrics
        record["stage"] = "issuer lookup"
        type_field(page, "#issuer-alias", "SYS")
        activate(page, "#resolve-issuer")
        expect(page.locator("#issuer-matches")).to_contain_text(
            "Choose a distinct issuer"
        )
        # The literal financial oracle below belongs to Alder, independent of candidate ordering.
        activate(page, '#issuer-matches button:text-is("Alder Systems · 0000123456")')
        record["selected_issuers"] = page.locator("#issuers").evaluate("e=>[...e.selectedOptions].map(o=>o.value)")
        assert record["selected_issuers"] == ["alder"]
        record["stage"] = "guidance and citations"
        type_field(page, "#question", "What is the full-year revenue guidance?")
        type_field(page, "#cutoff", "2026-06-01T10:00:00Z")
        activate(page, "#run")
        expect(page.locator("#result-heading")).to_have_text("Answered")
        page.screenshot(path=str(output / f"{name}-{zoom}-research.png"))
        citations = page.locator("#results [data-evidence]")
        count = citations.count()
        assert count >= 2
        for index in range(6):
            selector = f"#results [data-evidence]:nth-of-type({1})"
            invoker = citations.nth(index % count)
            invoker.focus()
            page.keyboard.press("Enter")
            expect(page.locator("dialog")).to_be_visible()
            page.keyboard.press("Escape")
            expect(page.locator("dialog")).not_to_be_visible()
            expect(invoker).to_be_focused()
        record["consecutive_citation_opens"] = 6
        expect(page.locator("#question")).to_have_value(
            "What is the full-year revenue guidance?"
        )
        activate(page, "#save-brief")
        record["stage"] = "claim confirmation and submission"
        page.locator("#brief-heading").wait_for()
        brief_id = page.locator(".brief").get_attribute("data-brief-id")
        claim_ids = page.locator("#secondary [data-claim-id]").evaluate_all(
            "(nodes)=>nodes.map(n=>n.dataset.claimId)"
        )
        for identity in claim_ids:
            claim_selector = f'#secondary [data-claim-id="{identity}"]'
            inspect = claim_selector + " [data-inspect-claim]"
            activate(page, inspect)
            expect(page.locator("dialog")).to_be_visible()
            for direction in ["Tab", "Shift+Tab"]:
                for _ in range(8):
                    page.keyboard.press(direction)
                    assert page.evaluate(
                        'document.querySelector("dialog").contains(document.activeElement)'
                    )
            page.screenshot(path=str(output / f"{name}-{zoom}-evidence.png"))
            page.keyboard.press("Escape")
            expect(page.locator("dialog")).not_to_be_visible()
            expect(page.locator(inspect)).to_be_focused()
            confirm = claim_selector + " [data-confirm-claim]"
            activate(page, confirm)
            expect(page.locator(confirm)).to_have_text("Confirmed")
        activate(page, "[data-submit-brief]")
        expect(page.locator(".brief")).to_have_attribute("data-state", "submitted")
        activate(page, "#logout")
        page.wait_for_url(args.url.rstrip("/") + "/")
        sign_in(page, args.url, credentials, "supervisor")
        record["stage"] = "supervisor review"
        activate(page, "#review-queue")
        selector = f'#secondary [data-brief-id="{brief_id}"] button'
        page.locator(selector).wait_for()
        activate(page, selector)
        page.locator('[data-review-decision="accepted"]').wait_for()
        activate(page, '[data-review-decision="accepted"]')
        expect(page.locator(".brief")).to_have_attribute("data-state", "accepted")
        page.screenshot(path=str(output / f"{name}-{zoom}-accepted.png"))
        record["stage"] = "empty and transient recovery"
        type_field(page, "#question", "No matching evidence for quasar")
        activate(page, "#run")
        expect(page.locator("#result-heading")).to_have_text("Abstained")
        record["empty_state"] = "passed"
        type_field(page, "#cutoff", "2026-06-01T10:00:00Z")
        type_field(page, "#question", "What is the full-year revenue guidance?")
        page.route("**/ui/queries", lambda route: route.abort(), times=1)
        activate(page, "#run")
        expect(page.locator("#error-summary")).to_be_visible()
        expect(page.locator("#question")).to_have_value(
            "What is the full-year revenue guidance?"
        )
        activate(page, "#error-summary button")
        expect(page.locator("#result-heading")).to_have_text("Answered")
        record["transient_failure_preserved_input_and_retry"] = "passed"
        expect(page.locator("#error-summary")).to_be_hidden()
        type_field(page, "#question", "Compare Q2 revenue year-over-year")
        record["stage"] = "financial comparison and cell locators"
        type_field(page, "#cutoff", "2026-08-01T12:00:00Z")
        page.locator("#sources").select_option(["10-Q"])
        activate(page, "#run")
        expect(page.locator("#result-heading")).to_have_text("Answered")
        expect(page.locator("#results")).to_contain_text("12000000 USD vs 10000000 USD")
        expect(page.locator("#results")).to_contain_text("20.00%")
        for index in range(2):
            citation = page.locator('#results [data-evidence^="cell-"]').nth(index)
            citation.focus()
            page.keyboard.press("Enter")
            expect(page.locator("dialog")).to_be_visible()
            expect(page.locator("#evidence-content")).to_contain_text("USD")
            page.keyboard.press("Escape")
            expect(page.locator("dialog")).not_to_be_visible()
            expect(citation).to_be_focused()
        page.screenshot(path=str(output / f"{name}-{zoom}-financial.png"))
        record["financial_ui_and_both_cell_locators"] = "passed"
        source = Path(__file__).parent / "vendor/axe-core/axe.min.js"
        record["stage"] = "accessibility"
        page.evaluate(source.read_text(encoding="utf-8"))
        scan = page.evaluate(
            "async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})"
        )
        (output / f"{name}-{zoom}-axe.json").write_text(
            json.dumps(scan, indent=2), encoding="utf-8"
        )
        record["axe_violations"] = [
            {"id": v["id"], "impact": v["impact"], "nodes": len(v["nodes"])}
            for v in scan["violations"]
        ]
        assert not scan["violations"], record["axe_violations"]
        record["keyboard_task"] = "passed"
        record["browser_version"] = context.browser.version
        if zoom == 1:
            record["stage"] = "320px reflow"
            page.set_viewport_size({"width": 320, "height": 900})
            size = page.evaluate(
                "({width:innerWidth,scroll:document.documentElement.scrollWidth})"
            )
            assert size["scroll"] <= size["width"], size
            page.screenshot(path=str(output / f"{name}-320-reflow.png"))
            record["reflow"] = size
        record["javascript_errors"] = errors
        assert not errors, errors
        record["verdict"] = "passed"
    except Exception as error:
        record["verdict"] = "failed"
        # Playwright call logs may echo typed passwords; retain only safe metadata.
        record["failure"] = type(error).__name__
        diagnostic = str(error)
        for password in credentials.values():
            diagnostic = diagnostic.replace(password, "<redacted>")
        record["diagnostic"] = diagnostic[:2500]
        record["ui_state"] = page.evaluate("""() => ({
          ready: document.readyState, path: location.pathname,
          width: innerWidth, scrollY, documentHeight: document.documentElement.scrollHeight,
          heading: document.getElementById('result-heading')?.textContent.trim(),
          busy: document.getElementById('run')?.disabled,
          dialogOpen: document.getElementById('evidence-dialog')?.open,
          documentFocused: document.hasFocus(),
          activeEvidence: document.activeElement?.dataset?.evidence,
          invokerEvidence: typeof evidenceInvoker === 'undefined' ? null : evidenceInvoker?.dataset?.evidence,
          errorVisible: document.getElementById('error-summary')?.hidden === false
        })""")
        page.screenshot(path=str(output / f"{name}-{zoom}-failure.png"))
    finally:
        context.close()
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--credentials", type=Path, required=True)
    parser.add_argument("--profiles", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("evidence/browser"))
    parser.add_argument("--browsers", nargs="+", choices=["Chrome", "Edge"])
    parser.add_argument("--zooms", nargs="+", type=int, choices=[1, 2])
    args = parser.parse_args()
    credentials = json.loads(args.credentials.read_text())
    args.output.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as playwright:
        for name, path in [
            ("Chrome", Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")),
            (
                "Edge",
                Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
            ),
        ]:
            if args.browsers and name not in args.browsers:
                continue
            for zoom in args.zooms or [1, 2]:
                result = run_variant(
                    playwright, path, name, zoom, args, credentials, args.output
                )
                results.append(result)
                print(
                    name, zoom, result["verdict"], result.get("failure", ""), flush=True
                )
    receipt = {
        "runs": results,
        "screen_reader_tasks": "UNVERIFIED: no manual assistive-technology task was performed",
        "conformance": "No full WCAG conformance claim; automated scan and native keyboard/zoom/reflow evidence only.",
        "zoom_reference": "https://chromium.googlesource.com/chromium/src/+/lkgr/chrome/browser/ui/zoom/chrome_zoom_level_prefs.cc",
    }
    (args.output / "browser-results.json").write_text(
        json.dumps(receipt, indent=2), encoding="utf-8"
    )
    return 0 if all(r["verdict"] == "passed" for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
