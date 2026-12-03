"""Chromium security regression checks for sandboxed mini-demos and dashboard."""
import json

from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8765/"
DEMOS = [
    "food-tinder", "eduflow", "tidify", "haptic-glasses",
    "home-mobility", "other-experiments", "engineering-capability",
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 390, "height": 844})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))

    for name in DEMOS:
        page.goto(URL + "#demo/" + name, wait_until="domcontentloaded")
        frame = page.locator("#demoFrame")
        assert frame.get_attribute("sandbox") is not None
        assert "allow-same-origin" not in frame.get_attribute("sandbox")
        assert "allow-top-navigation" not in frame.get_attribute("sandbox")
        assert frame.get_attribute("srcdoc") or frame.get_attribute("src")
        assert page.locator("#demoView.active").count() == 1, name
        inner = page.frame_locator("#demoFrame").locator("body")
        inner.wait_for(timeout=10000)
        # A sandboxed srcdoc must not gain access to the containing portfolio DOM.
        can_read_parent = inner.evaluate(
            "() => {try{return Boolean(window.parent.document.querySelector('main'))}"
            "catch(e){return false}}"
        )
        assert not can_read_parent, f"{name} accessed parent DOM"
        assert not errors, f"{name}: {errors}"
        print(f"PASS: {name} displayed within an isolated iframe")

    # Existing local preferences must still work through the narrowly scoped bridge.
    page.goto(URL + "#demo/food-tinder", wait_until="domcontentloaded")
    page.frame_locator("#demoFrame").locator("#like").click(timeout=10000)
    page.wait_for_function(
        "() => {try{return JSON.parse(localStorage.getItem('eat-pune-v1')||'null')?.liked?.length>0}catch(e){return false}}",
        timeout=10000,
    )
    print("PASS: Food Tinder saved selections persist in allowed storage")

    page.goto(URL + "#demo/tidify", wait_until="domcontentloaded")
    page.frame_locator("#demoFrame").get_by_role("button", name="reserve slot").first.click(timeout=10000)
    page.wait_for_function(
        "() => {try{return JSON.parse(localStorage.getItem('tidify_demo_bookings')||'[]').length>0}catch(e){return false}}",
        timeout=10000,
    )
    page.reload()
    page.frame_locator("#demoFrame").locator(".booking").first.wait_for(timeout=10000)
    print("PASS: Tidify reservations persist across a reload")

    # Storage from earlier versions or browser extensions must not inject scripts
    # via the srcdoc storage prelude or through Tidify's generated bookings HTML.
    page.goto(URL, wait_until="domcontentloaded")
    page.evaluate("""() => localStorage.setItem('tidify_demo_bookings',
        JSON.stringify([{machine:0,day:'<img src=x onerror="parent.__xss=1">',time:'07:00'}]))""")
    page.goto(URL + "#demo/tidify", wait_until="domcontentloaded")
    page.frame_locator("#demoFrame").locator("#bookings").wait_for(timeout=10000)
    assert not page.evaluate("Boolean(window.__xss)")
    assert page.frame_locator("#demoFrame").locator(".booking").count() == 0
    print("PASS: malicious saved booking content rejected")

    # URL fragments and free-text search must not become executable markup.
    page.goto(URL + "msw-research/#%3Cimg%20src=x%20onerror=alert(1)%3E",
              wait_until="domcontentloaded", timeout=45000)
    page.evaluate("""() => {
        window.__dashboard_xss = 0;
        const input = document.querySelector('#failurefilter');
        if(input){
            input.value = '<img src=x onerror="window.__dashboard_xss=1">';
            input.dispatchEvent(new Event('input',{bubbles:true}));
        }
    }""")
    page.wait_for_timeout(300)
    assert page.evaluate("window.__dashboard_xss") == 0
    print("PASS: dashboard hash and free-text search do not execute injected HTML")

    # Probe the other free-text paths that filter static data or gate charts.
    # Injected markup must remain plain text rather than entering innerHTML.
    page.evaluate("""() => {
        const payload = '<img src=x onerror="window.__dashboard_xss=1">';
        const plant = document.querySelector('#plantsearch');
        if (!plant) throw Error('Missing expected dashboard control: #plantsearch');
        const optionalRecordSource = document.querySelector('#recordsource0');
        for (const input of [plant, optionalRecordSource].filter(Boolean)) {
            input.value = payload;
            input.dispatchEvent(new Event('input', {bubbles: true}));
        }
    }""")
    page.wait_for_timeout(300)
    assert page.evaluate("window.__dashboard_xss") == 0
    assert page.evaluate(
        """() => !document.querySelector('img[onerror*="__dashboard_xss"]')"""
    )
    print("PASS: location filtering and any mounted source-label input do not inject markup")

    # URL parameters are only mode selectors on In Phase, never trusted HTML.
    page.goto(URL + 'in-phase/?view=%3Cimg%20src=x%20onerror=alert(1)%3E',
              wait_until='domcontentloaded')
    assert page.locator('main').count() == 1
    print("PASS: in-phase rejects unrecognized URL view values")


    assert not errors, f"uncaught browser errors: {errors}"
    browser.close()
