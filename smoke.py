"""Exercise the local app and refresh its README preview."""

import os

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 980})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(os.getenv("DEMO_URL", "http://127.0.0.1:18102/"))
    page.wait_for_selector("#matrix button")
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.screenshot(path="docs/preview.png")
    page.locator("#prev").click()
    assert page.locator("#day").input_value() == "2012-09-11"
    page.locator("#interval").select_option(label="95%")
    page.locator("#heat").select_option(value="error")
    page.locator("#matrix button").first.click()
    assert page.locator("#day").input_value() == "2012-01-01"
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert not errors, errors
    assert not page.locator("#err").is_visible()
    browser.close()
