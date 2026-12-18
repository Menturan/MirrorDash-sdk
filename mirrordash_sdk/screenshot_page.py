"""Runs under `uv run --with playwright`, not in the SDK's own environment: opens the mirror, waits until
the module's card has content and saves two pictures. Usage:
    screenshot_page.py URL INSTANCE CARD_PNG SCREEN_PNG WIDTH HEIGHT
Exit code 0 when the card was saved, 1 when it stayed empty (the whole screen is saved either way)."""
import sys

from playwright.sync_api import TimeoutError as PlaywrightTimeout, sync_playwright

url, instance, card_png, screen_png, width, height = sys.argv[1:7]
CARD = f'[data-module="{instance}"]'
# The kiosk page (static/js/kiosk/core.js) puts each instance's html in a shadow root on its [data-module]
# element; the element stays hidden while the html is empty. The first child of the shadow root is <style>.
HAS_CONTENT = """selector => {
    const card = document.querySelector(selector);
    return !!card && !card.hidden && !!card.shadowRoot
        && [...card.shadowRoot.children].some(el => el.tagName !== 'STYLE');
}"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    try:
        page = browser.new_page(viewport={"width": int(width), "height": int(height)})
        page.goto(url)
        try:
            page.wait_for_function(HAS_CONTENT, arg=CARD, timeout=30_000)
        except PlaywrightTimeout:
            page.screenshot(path=screen_png)
            sys.exit(1)
        page.wait_for_timeout(1500)  # the card slides in and icons are drawn
        page.screenshot(path=screen_png)
        page.locator(CARD).screenshot(path=card_png)
    finally:
        browser.close()
