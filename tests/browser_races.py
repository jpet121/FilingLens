"""Fault-inject delayed real responses around a received access invalidation."""

import argparse
import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright, expect


async def variant(playwright, path, name, args, credentials):
    browser = await playwright.chromium.launch(executable_path=path, headless=True)
    context = await browser.new_context(ignore_https_errors=True)
    page = await context.new_page()
    await page.goto(args.url)
    await page.locator("#username").fill("analyst")
    await page.locator("#password").fill(credentials["analyst"])
    await page.locator("#login-form button").click()
    await page.wait_for_url("**/ui/research")
    await page.locator("#question").fill("What is the full-year revenue guidance?")
    await page.locator("#cutoff").fill("2026-06-01T10:00:00Z")
    await page.locator("#run").click()
    await expect(page.locator("#result-heading")).to_have_text("Answered")
    await page.locator("#save-brief").click()
    await page.locator(".brief").wait_for()
    brief_id = await page.locator(".brief").get_attribute("data-brief-id")
    held = []

    async def hold(route):
        response = await route.fetch()
        held.append((route, response))

    await page.route("**/api/v1/passages/F1", hold)
    await page.locator('#results [data-evidence="F1"]').first.click()
    for _ in range(50):
        if held:
            break
        await page.wait_for_timeout(50)
    assert held
    fence_version = 1

    async def invalidate(route):
        await route.fulfill(
            json={"fence": "fault-injected-invalidation-" + str(fence_version)}
        )

    await page.route("**/api/v1/fence", invalidate)
    await page.evaluate('window.dispatchEvent(new Event("focus"))')
    await expect(page.locator("#live-status")).to_contain_text(
        "Access or serving controls changed"
    )
    route, response = held.pop()
    await route.fulfill(response=response)
    await expect(page.locator("dialog")).to_be_visible()
    assert "We reaffirm" not in await page.locator("#evidence-content").inner_text()
    assert (
        "Outlook / paragraph 1"
        not in await page.locator("#evidence-content").inner_text()
    )
    await page.keyboard.press("Escape")
    # Reopen through the genuine user brief list, then delay its permitted fragment.
    await page.locator("#my-briefs").click()
    button = page.locator(f'#secondary [data-brief-id="{brief_id}"] button')
    await button.wait_for()
    await page.route("**/ui/briefs/" + brief_id, hold)
    await button.click()
    for _ in range(50):
        if held:
            break
        await page.wait_for_timeout(50)
    assert held
    fence_version = 2
    await page.evaluate('window.dispatchEvent(new Event("focus"))')
    await expect(page.locator("#secondary")).to_be_empty()
    route, response = held.pop()
    await route.fulfill(response=response)
    await page.wait_for_timeout(200)
    assert await page.locator("#secondary").inner_text() == ""
    result = {
        "browser": name,
        "version": browser.version,
        "evidence_stale_response": "suppressed",
        "brief_stale_response": "suppressed",
        "scope": "Real authenticated responses delayed by test transport; simulated received invalidation, separate server-side revocation tests apply.",
    }
    await browser.close()
    return result


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--credentials", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("evidence/browser/stale-response-races.json"))
    args = parser.parse_args()
    credentials = json.loads(args.credentials.read_text())
    async with async_playwright() as playwright:
        results = []
        for name, path in [
            ("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            ("Edge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        ]:
            results.append(await variant(playwright, path, name, args, credentials))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps({"runs": results, "verdict": "passed"}, indent=2)
    )
    print("Chrome/Edge stale evidence and brief response races passed")


if __name__ == "__main__":
    asyncio.run(main())
