import asyncio
import json
from pathlib import Path

from playwright.async_api import async_playwright


async def screen_shot():
    translations = json.loads((Path(__file__).parent / "data/plantes_mix.json").read_text("utf8"))
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page(viewport={"width": 2800, "height": 2800})
            loop = asyncio.get_running_loop()
            capture_after = loop.time() + 30
            await page.goto("https://hd2galaxy.com/", wait_until="domcontentloaded")
            # The sidebar heading is visible even before the galaxy data arrives.
            await page.locator('img.planet[id^="planet_"]').nth(1).wait_for(
                state="visible", timeout=45000
            )
            await asyncio.sleep(max(0, capture_after - loop.time()))
            dialog = page.get_by_role("dialog").filter(has_text="INCOMING MESSAGE FROM SUPER EARTH")
            if await dialog.is_visible():
                await dialog.locator("header button, .mantine-Modal-close").first.click()
                await dialog.wait_for(state="hidden")
            await page.evaluate("""translations => {
                const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
                const keys = Object.keys(translations).sort((a, b) => b.length - a.length);
                while (walker.nextNode()) {
                    const node = walker.currentNode;
                    if (!node.parentElement || node.parentElement.closest('script,style')) continue;
                    let value = node.nodeValue;
                    for (const key of keys) value = value.split(key).join(translations[key]);
                    if (value !== node.nodeValue) node.nodeValue = value;
                }
            }""", translations)
            return await page.screenshot(full_page=True, style=".mantine-Modal-root, .mantine-Modal-overlay, .mantine-Modal-inner { display: none !important }")
        finally:
            await browser.close()
