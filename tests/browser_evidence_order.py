"""Delayed real source responses must preserve the current reader and its focus."""

import argparse
import asyncio
import json
from pathlib import Path

from playwright.async_api import async_playwright, expect


async def variant(playwright, executable, name, args, credentials):
    browser = await playwright.chromium.launch(executable_path=executable, headless=True)
    context = await browser.new_context(ignore_https_errors=True)
    page = await context.new_page()
    errors = []
    page.on("pageerror", lambda _: errors.append("script error"))
    row = {"browser": name, "passed": False}
    held = {}
    try:
        await page.goto(args.url)
        await page.locator("#username").fill("analyst")
        await page.locator("#password").fill(credentials["analyst"])
        await page.locator("#login-form button").click()
        await page.wait_for_url("**/ui/research")
        await page.locator("#issuers").select_option("alder")
        await page.locator("#sources").select_option("8-K")
        await page.locator("#cutoff").fill("2026-11-20T18:00:00Z")
        await page.locator("#question").fill("What is the full-year revenue guidance?")
        await page.locator("#run").click()
        await expect(page.locator("#result-heading")).to_have_text("Answered")
        ids = ["F1", "DEMO-ALDER-8-K_A-CONTRACT-Outlook"]

        async def hold(route):
            response = await route.fetch()
            held[route.request.url.rsplit("/", 1)[-1]] = (route, response)

        await page.route("**/api/v1/passages/**", hold)
        first = page.locator('#results [data-evidence="' + ids[0] + '"]').first
        second = page.locator('#results [data-evidence="' + ids[1] + '"]').first
        await first.click()
        # Escape must dismiss the selected reader even while its real source response is pending.
        await page.keyboard.press("Escape")
        await expect(page.locator("dialog")).not_to_be_visible()
        await second.click()
        for _ in range(200):
            if len(held) == 2: break
            await page.wait_for_timeout(50)
        assert len(held) == 2
        route, response = held[ids[1]]
        await route.fulfill(response=response)
        await expect(page.locator("dialog")).to_be_visible()
        await expect(page.locator("#evidence-content")).to_contain_text("CONTRACT / Outlook")
        await page.keyboard.press("Escape")
        await expect(page.locator("dialog")).not_to_be_visible()
        await expect(second).to_be_focused()
        route, response = held[ids[0]]
        async with page.expect_request_finished(lambda request: request.url.endswith("/" + ids[0])):
            await route.fulfill(response=response)
        await page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
        await expect(page.locator("dialog")).not_to_be_visible()
        await expect(second).to_be_focused()
        assert not errors
        row.update(passed=True, stale_reader_reopened=False, latest_invoker_retained=True, javascript_errors=0)
    except Exception as error:
        row["failure_category"] = type(error).__name__
        # Source fixture metadata is public; passwords and network callback parameters are never logged.
        row["dialog_open"] = await page.locator("dialog").evaluate("d=>d.open")
    finally:
        await context.close()
        await browser.close()
    return row


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--url", default="https://127.0.0.1:8843")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    env = json.loads((args.runtime / "environment.json").read_text())
    credentials = json.loads((Path(env["FILINGLENS_HOME"]) / "credentials.json").read_text())
    expect.set_options(timeout=20000)
    rows = []
    async with async_playwright() as playwright:
        for executable, name in [(r"C:\Program Files\Google\Chrome\Application\chrome.exe", "Chrome"),
                                  (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "Edge")]:
            rows.append(await variant(playwright, executable, name, args, credentials))
    result = {"scope": "Delayed delivery of real authorized source responses through the public browser interface",
              "passed": sum(row["passed"] for row in rows), "failed": sum(not row["passed"] for row in rows), "rows": rows}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
    return bool(result["failed"])


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
