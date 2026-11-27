"""Exercise the approved visual design through the actual public browser UI."""

import argparse
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--actors", nargs="+")
    parser.add_argument("--browsers", nargs="+", choices=["Chrome", "Edge"])
    parser.add_argument("--phase", choices=["shell", "workspace", "result-position"], default="workspace")
    args = parser.parse_args()
    environment = json.loads((args.runtime / "environment.json").read_text())
    credentials = json.loads((Path(environment["FILINGLENS_HOME"]) / "credentials.json").read_text())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    expect.set_options(timeout=20000)
    rows = []

    def accessibility(page, row, state):
        page.evaluate(Path("tests/vendor/axe-core/axe.min.js").read_text(encoding="utf-8"))
        violations = page.evaluate("async () => (await axe.run(document, {runOnly:{type:'tag', values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}})).violations.map(item => ({id:item.id, impact:item.impact, targets:item.nodes.map(node=>node.target)}))")
        row.setdefault("accessibility", {})[state] = violations
        assert violations == []

    def screenshot(page, name, actor, state):
        if actor in ("analyst", "operator", "compliance", "owner"):
            page.screenshot(path=str(args.output.parent / f"{name.lower()}-{actor}-{state}.png"))
    with sync_playwright() as playwright:
        for name, executable in [
            ("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            ("Edge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        ]:
            if args.browsers and name not in args.browsers:
                continue
            browser = playwright.chromium.launch(executable_path=executable, headless=True)
            for actor in args.actors or sorted(credentials):
                context = browser.new_context(ignore_https_errors=True, viewport={"width": 1440, "height": 1080})
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda _: errors.append("script error"))
                row = {"browser": name, "version": browser.version, "actor": actor, "phase": args.phase, "passed": False}
                stage = "sign-in design"
                try:
                    page.goto("https://127.0.0.1:8843")
                    assert page.locator("body").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(11, 14, 17)"
                    expect(page.get_by_role("heading", name="Sign in to the research desk")).to_be_visible()
                    if args.phase in ("workspace", "result-position"):
                        accessibility(page, row, "sign-in")
                        screenshot(page, name, actor, "sign-in")
                    page.locator("#username").fill(actor)
                    page.locator("#password").fill(credentials[actor])
                    page.locator("#login-form button").click()
                    page.wait_for_url("**/ui/research")
                    stage = "workspace shell"
                    assert page.locator("body").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(11, 14, 17)"
                    expect(page.get_by_role("navigation", name="Workspace")).to_be_visible()
                    assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
                    if actor not in ("operator", "compliance", "owner"):
                        assert page.locator("#run").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(252, 213, 53)"
                    if args.phase in ("workspace", "result-position"):
                        if actor not in ("operator", "compliance", "owner"):
                            stage = "answer and source layout"
                            page.locator("#cutoff").fill("2026-11-20T18:00:00Z")
                            page.locator("#sources").select_option("8-K")
                            page.locator("#question").fill("where are sales expected to land this year?")
                            page.locator("#run").click()
                            expect(page.locator("#result-heading")).to_have_text("Answered")
                            if args.phase == "result-position":
                                stage = "result below sticky header"
                                card = page.locator("#results > article").bounding_box()
                                header = page.locator(".app-header").bounding_box()
                                row["result_top"] = card["y"]
                                row["header_bottom"] = header["y"] + header["height"]
                                assert card["y"] >= header["y"] + header["height"]
                            answer = page.get_by_role("region", name="Answer", exact=True)
                            sources = page.get_by_role("region", name="Source evidence", exact=True)
                            expect(answer).to_be_visible()
                            expect(sources).to_be_visible()
                            assert answer.bounding_box()["x"] < sources.bounding_box()["x"]
                            accessibility(page, row, "answer")
                            screenshot(page, name, actor, "research")
                            stage = "source reader"
                            citation = page.locator("#results .claim [data-evidence]").first
                            citation.click()
                            dialog = page.get_by_role("dialog", name="Evidence", exact=True)
                            expect(dialog).to_be_visible()
                            box = dialog.bounding_box()
                            assert box["x"] > 700 and box["width"] <= 600
                            expect(page.locator("#evidence-content")).to_contain_text("assuming timely renewal")
                            accessibility(page, row, "source reader")
                            screenshot(page, name, actor, "source")
                            page.keyboard.press("Escape")
                            expect(citation).to_be_focused()
                            stage = "brief and review views"
                            page.locator("#my-briefs").click()
                            expect(page.get_by_role("heading", name="My briefs", exact=True)).to_be_visible()
                            if actor.startswith("supervisor"):
                                page.locator("#review-queue").click()
                                expect(page.get_by_role("heading", name="Review queue", exact=True)).to_be_visible()
                            stage = "guide and prepared brief"
                            page.get_by_role("link", name="Demo guide", exact=True).click()
                            page.wait_for_load_state("load")
                            expect(page.get_by_role("heading", name="Demo guide", exact=True)).to_be_visible()
                            expect(page.locator("body")).to_have_css("background-color", "rgb(11, 14, 17)")
                            expect(page.locator(".demo-recipe")).to_have_count(13)
                            accessibility(page, row, "demo guide")
                            screenshot(page, name, actor, "guide")
                            page.get_by_role("link", name=f"Demo Draft · {actor} · draft", exact=True).click()
                            expect(page.locator("#brief-heading")).to_be_visible()
                            accessibility(page, row, "prepared brief")
                            screenshot(page, name, actor, "brief")
                        else:
                            stage = "operations view"
                            assert page.locator("#question").count() == 0
                            assert page.locator("#issuer-alias").count() == 0
                            page.locator("#operations").click()
                            expect(page.locator("#ops-panel")).to_contain_text("quarantined")
                            accessibility(page, row, "operations")
                            screenshot(page, name, actor, "operations")
                            if actor in ("compliance", "owner"):
                                page.locator("#evaluations").click()
                                expect(page.locator("#secondary")).to_contain_text("EV-06")
                                accessibility(page, row, "evaluation")
                                screenshot(page, name, actor, "evaluation")
                                page.locator("#audit").click()
                                expect(page.get_by_role("heading", name="Audit events", exact=True)).to_be_visible()
                                accessibility(page, row, "audit")
                                screenshot(page, name, actor, "audit")
                        stage = "narrow reflow"
                        page.set_viewport_size({"width": 320, "height": 900})
                        assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
                        accessibility(page, row, "320px")
                        screenshot(page, name, actor, "narrow")
                        expect(page.locator("#error-summary")).to_be_hidden()
                    assert errors == []
                    row["passed"] = True
                except Exception as error:
                    row.update(stage=stage, failure_type=type(error).__name__)
                finally:
                    row["javascript_error_count"] = len(errors)
                    rows.append(row)
                    context.close()
                    args.output.write_text(json.dumps({
                        "scope": "Actual local UI; automated evidence does not establish application acceptance or full WCAG conformance",
                        "passed": sum(item["passed"] for item in rows),
                        "failed": sum(not item["passed"] for item in rows), "runs": rows,
                    }, indent=2), encoding="utf-8")
                    print(f"{name}/{actor}: {'PASS' if row['passed'] else 'FAIL'}", flush=True)
            browser.close()
    raise SystemExit(1 if any(not row["passed"] for row in rows) else 0)


if __name__ == "__main__":
    main()
