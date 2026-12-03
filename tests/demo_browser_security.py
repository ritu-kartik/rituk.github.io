from pathlib import Path
import json
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8765/"
DEMOS = ["food-tinder", "eduflow", "tidify", "haptic-glasses", "home-mobility", "other-experiments", "engineering-capability"]

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 390, "height": 844})
    for name in DEMOS:
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(URL + "#demo/" + name, wait_until="domcontentloaded")
        page.wait_for_timeout(450)
        frame = page.locator("#demoFrame")
        assert frame.get_attribute("sandbox") is not None
        assert "allow-same-origin" not in frame.get_attribute("sandbox")
        assert frame.get_attribute("srcdoc") or frame.get_attribute("src")
        assert page.locator("#demoView.active").count() == 1, name
        assert not errors, f"{name}: {errors}"
        print(f"PASS: {name} opened with sandbox; no uncaught JS exceptions")

    page.goto(URL + "#demo/food-tinder", wait_until="domcontentloaded")
    page.wait_for_timeout(350)
    frame = page.frame_locator("#demoFrame")
    assert frame.locator("body").count() == 1
    page.goto(URL + "#demo/tidify", wait_until="domcontentloaded")
    page.wait_for_timeout(350)
    assert page.frame_locator("#demoFrame").locator("body").count() == 1
    browser.close()
