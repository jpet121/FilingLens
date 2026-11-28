"""Rehearse the published semantic demo verbatim through installed browsers.

Uses existing accounts/data and public browser actions only. No response mocks,
database writes outside normal research, retries, or password-bearing artifacts.
"""

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


CUTOFF = "2026-11-20T18:00:00Z"
RESEARCH_ACTORS = [
    "analyst", "analyst2", "analyst3", "analyst4", "analyst5",
    "supervisor", "supervisor2", "outsider",
]
OPERATIONAL_ACTORS = ["operator", "compliance", "owner"]
ISSUERS = {
    "alder": ("Aldar Systms", "Alder Systems", "0000123456"),
    "alpine": ("Alpine Systems", "Alpine Systems", "0000654321"),
    "cedar": ("Cedar", "Cedar Systems", "0000777777"),
}
QUALIFIER = "assuming timely renewal of the supply contract"
COMPARISONS = {
    "alder": {2026: ("13000000", "10000000"), 2025: ("12000000", "9000000")},
    "alpine": {2026: ("26000000", "20000000"), 2025: ("24000000", "18000000")},
    "cedar": {2026: ("39000000", "30000000"), 2025: ("36000000", "27000000")},
}


def rehearse(page, issuer, steps):
    """The same ordered positive script, without resetting between its queries."""
    page.locator("#cutoff").fill(CUTOFF)
    allowed = page.locator("#issuers option").evaluate_all(
        "options => options.map(option => option.value)"
    )
    assert allowed == (["cedar"] if issuer == "cedar" else ["alder", "alpine"])
    fragment, name, cik = ISSUERS[issuer]
    page.locator("#issuer-alias").fill(fragment)
    candidate = page.locator("#issuer-suggestions button").filter(has_text=name)
    expect(candidate).to_have_count(1)
    expect(candidate).to_contain_text(cik)
    candidate.click()
    expect(page.locator("#issuers")).to_have_value(issuer)
    steps.append({"step": "issuer", "input": fragment, "confirmed": name, "cik": cik})

    def inspect_claim_sources(year=None):
        cells = []
        source_issuers = []
        for button in page.locator("#results .claim [data-evidence]").all():
            with page.expect_response(lambda response: "/api/v1/passages/" in response.url) as pending:
                button.click()
            response = pending.value
            assert response.status == 200
            source = response.json()
            assert source["metadata"]["issuer_id"] == issuer
            source_issuers.append(source["metadata"]["issuer_id"])
            expect(page.locator("#evidence-dialog")).to_be_visible()
            if source.get("cell"):
                cell = source["cell"]
                cells.append((cell["period_end"], cell["normalized_decimal"]))
            page.keyboard.press("Escape")
            expect(button).to_be_focused()
        assert source_issuers
        if year:
            current, prior = COMPARISONS[issuer][year]
            assert (f"{year}-06-30", current) in cells
            assert (f"{year - 1}-06-30", prior) in cells
        steps.append({"step": "claim source identity" if not year else f"{year} source identity and operands",
                      "source_issuers": source_issuers, "cells": cells, "passed": True})

    def run(label, question=None, required=(), year=None):
        if question is not None:
            page.locator("#question").fill(question)
        typed = page.locator("#question").input_value()
        step = {"step": label, "question": typed, "passed": False}
        steps.append(step)
        with page.expect_response(
            lambda response: response.url.endswith("/ui/queries")
            and response.request.method == "POST"
        ) as pending:
            page.locator("#run").click()
        response = pending.value
        step["http_status"] = response.status
        assert response.status == 200
        expect(page.locator("#run")).to_be_enabled()
        expect(page.locator("#result-heading")).to_have_text("Answered")
        expect(page.locator("#results")).to_contain_text(CUTOFF)
        expect(page.locator("#error-summary")).to_be_hidden()
        expect(page.locator("#question")).to_have_value(typed)
        citations = page.locator("#results [data-evidence]")
        assert citations.count() > 0
        for text in required:
            expect(page.locator("#results")).to_contain_text(text)
        step.update(
            passed=True, status="Answered", citations=citations.count(),
            verified_text=list(required),
        )
        inspect_claim_sources(year)

    page.locator("#sources").select_option("8-K")
    page.locator("#question").fill("where are sal")
    suggestion = page.locator("#question-suggestions button").first
    expect(suggestion).to_be_visible()
    page.locator("#question").press("Alt+ArrowDown")
    expect(suggestion).to_be_focused()
    chosen = suggestion.inner_text()
    page.keyboard.press("Enter")
    expect(page.locator("#question")).to_have_value(chosen)
    assert "guidance" in chosen.lower()
    assert page.locator("#results [data-query-id]").count() == 0
    steps.append({"step": "prediction", "input": "where are sal", "chosen": chosen})
    run("prediction answer", required=(QUALIFIER,))
    run(
        "typo answer", "revnue guidnce?",
        ("revnue → revenue", "guidnce → guidance", QUALIFIER),
    )
    citation = page.locator("#results [data-evidence]").first
    citation.click()
    expect(page.locator("#evidence-dialog")).to_be_visible()
    expect(page.locator("#evidence-content")).to_contain_text(QUALIFIER)
    page.keyboard.press("Escape")
    expect(page.locator("#evidence-dialog")).not_to_be_visible()
    expect(citation).to_be_focused()
    steps.append({"step": "inspect source and Escape", "passed": True})
    run(
        "conversational guidance", "where are sales expected to land this year?",
        ("Interpreted as:", "2026", "full-year revenue guidance", QUALIFIER),
    )
    page.locator("#sources").select_option("10-Q")
    current, prior = COMPARISONS[issuer][2026]
    run(
        "2026 comparison", "Compare Q2 2026 revenue year over year",
        ("30.00%", f"{current} USD vs {prior} USD"), year=2026,
    )
    current, prior = COMPARISONS[issuer][2025]
    run(
        "2025 follow-up", "what about 2025?",
        ("33.33%", f"{current} USD vs {prior} USD", "Using your previous research context with the same filters."),
        year=2025,
    )
    page.get_by_role("button", name="Reset", exact=True).click()
    expect(page.locator("#question")).to_have_value("")
    expect(page.locator("#results")).to_be_empty()
    steps.append({"step": "Reset", "passed": True})
    # Additional guard after the exact positive script: no inherited comparison.
    page.locator("#question").fill("what about 2025?")
    with page.expect_request(lambda request: request.url.endswith("/ui/queries") and request.method == "POST") as pending:
        page.locator("#run").click()
    assert "context_query_id" not in pending.value.post_data_json
    expect(page.locator("#run")).to_be_enabled()
    heading = page.locator("#result-heading")
    expect(heading).to_be_visible()
    assert heading.inner_text().strip() in {"Clarify", "Abstained"}
    expect(page.locator("#results")).not_to_contain_text("Using your previous research context")
    expect(page.locator("#results .claim h3")).to_have_count(0)
    steps.append({"step": "additional Reset context guard", "context_omitted": True,
                  "status": heading.inner_text().strip(), "passed": True})
    page.get_by_role("button", name="Reset", exact=True).click()


def operational(page, actor, steps):
    assert page.locator("#question").count() == 0
    assert page.locator("#issuer-alias").count() == 0
    page.locator("#operations").click()
    expect(page.locator("#ops-panel")).to_contain_text("quarantined")
    steps.append({"step": "populated operations; no research boxes", "passed": True})
    if actor in ("compliance", "owner"):
        page.locator("#evaluations").click()
        expect(page.locator("#secondary")).to_contain_text("EV-06")
        page.locator("#audit").click()
        expect(page.locator("#secondary")).to_contain_text("demo_workflows_prepared")
        steps.append({"step": "populated evaluation and audit", "passed": True})
    page.get_by_role("link", name="Demo guide", exact=True).click()
    expect(page.get_by_role("heading", name="Demo guide", exact=True)).to_be_visible()
    assert page.locator(".demo-recipe").count() == 0
    page.get_by_role("link", name="Return to workspace", exact=True).click()
    steps.append({"step": "role-specific demo guide", "passed": True})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--url", default="https://127.0.0.1:8843")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--actors", nargs="+")
    parser.add_argument("--browsers", nargs="+", choices=["Chrome", "Edge"])
    parser.add_argument("--issuers", nargs="+", choices=list(ISSUERS))
    args = parser.parse_args()
    try:
        checkout_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parents[1],
            stderr=subprocess.DEVNULL, text=True,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        checkout_commit = None
    settings = json.loads((args.runtime / "environment.json").read_text())
    credentials = json.loads((Path(settings["FILINGLENS_HOME"]) / "credentials.json").read_text())
    actors = args.actors or RESEARCH_ACTORS + OPERATIONAL_ACTORS
    assert set(actors).issubset(RESEARCH_ACTORS + OPERATIONAL_ACTORS)
    expect.set_options(timeout=20000)
    rows = []
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        for name, executable in [
            ("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            ("Edge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        ]:
            if args.browsers and name not in args.browsers:
                continue
            browser = playwright.chromium.launch(executable_path=executable, headless=True)
            context = browser.new_context(
                ignore_https_errors=True, viewport={"width": 1280, "height": 1000},
            )
            page = context.new_page()
            errors = []
            deletes = []
            page.on("pageerror", lambda _: errors.append("script error"))
            page.on("response", lambda response: deletes.append(response.status) if response.url.endswith("/api/v1/session") and response.request.method == "DELETE" else None)
            for actor in actors:
                entitled = ["cedar"] if actor == "outsider" else ["alder", "alpine"]
                issuers = [None] if actor in OPERATIONAL_ACTORS else [
                    issuer for issuer in entitled if not args.issuers or issuer in args.issuers
                ]
                for issuer in issuers:
                    errors.clear()
                    deletes.clear()
                    row = {"browser": name, "version": browser.version, "actor": actor,
                           "issuer": issuer, "cutoff": CUTOFF, "steps": [], "passed": False}
                    try:
                        page.goto(args.url)
                        page.locator("#username").fill(actor)
                        page.locator("#password").fill(credentials[actor])
                        page.locator("#login-form button").click()
                        page.wait_for_url("**/ui/research")
                        row["steps"].append({"step": "login", "passed": True})
                        if issuer:
                            rehearse(page, issuer, row["steps"])
                        else:
                            operational(page, actor, row["steps"])
                        sign_out = {"step": "sign out", "passed": False}
                        row["steps"].append(sign_out)
                        page.get_by_role("button", name="Sign out", exact=True).click()
                        expect(page.locator("#login-form")).to_be_visible()
                        sign_out["passed"] = True
                        assert not errors
                        row["passed"] = True
                    except Exception as error:
                        # Never serialize Playwright call logs: they may echo passwords.
                        row["failure_type"] = type(error).__name__
                        row["stage"] = row["steps"][-1]["step"] if row["steps"] else "login"
                        if page.locator("#logout").count():
                            heading = page.locator("#result-heading")
                            row["observed_status"] = heading.inner_text().strip() if heading.count() else "cleared"
                            row["error_visible"] = page.locator("#error-summary").is_visible()
                    finally:
                        row["javascript_error_count"] = len(errors)
                        row["delete_statuses"] = list(deletes)
                        rows.append(row)
                        if not row["passed"]:
                            # Preserve the failure, then isolate subsequent cases.
                            context.clear_cookies()
                        print(f"{name}/{actor}/{issuer or 'operations'}: {'PASS' if row['passed'] else 'FAIL'}", flush=True)
                        args.output.write_text(json.dumps({
                            "scope": "Exact published local semantic demo; native browsers, actual sources and local encoder; no acceptance/release claim",
                            "rehearsal_reference_commit": "e4991af66cfebddc43e0362721734395a13d19fb",
                            "recorder_checkout_commit": checkout_commit,
                            "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
                            "passed": sum(item["passed"] for item in rows),
                            "failed": sum(not item["passed"] for item in rows), "runs": rows,
                        }, indent=2), encoding="utf-8")
            context.close()
            browser.close()
    raise SystemExit(1 if any(not row["passed"] for row in rows) else 0)


if __name__ == "__main__":
    main()
