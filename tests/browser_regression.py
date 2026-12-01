#!/usr/bin/env python3
"""Compare deployed-page behavior and appearance against the unmodified main branch.

Two local HTTP servers are required, at BASELINE_URL and CANDIDATE_URL.
Screenshots and JSON reports are written to browser-test-artifacts/.
This is a Chromium regression check, not a complete manual QA certification.
"""
import json
import os
from pathlib import Path
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASELINE_URL", "http://127.0.0.1:8765")
NEW = os.environ.get("CANDIDATE_URL", "http://127.0.0.1:8766")
OUT = Path("browser-test-artifacts")
OUT.mkdir(exist_ok=True)
PAGES = ["", "msw-research/", "in-phase/", "moduforge/", "engineering-capability/"]
WIDTHS = [320, 375, 390, 768, 1024, 1440, 1920]
RESULTS = []
FAILURES = []


def visit(browser, root, path, width):
    context = browser.new_context(
        viewport={"width": width, "height": 900},
        device_scale_factor=1,
        reduced_motion="reduce",
        color_scheme="light",
    )
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    response = page.goto(root + "/" + path, wait_until="domcontentloaded", timeout=45000)
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(500)
    info = page.evaluate("""() => ({
        title: document.title,
        scrollWidth: document.documentElement.scrollWidth,
        clientWidth: document.documentElement.clientWidth,
        duplicateIds: [...document.querySelectorAll('[id]')].map(e => e.id)
            .filter((id,i,a) => id && a.indexOf(id) !== i).filter((id,i,a) => a.indexOf(id) === i),
        brokenLocalAnchors: [...document.querySelectorAll('a[href^="#"]')]
            .map(a => a.getAttribute('href').slice(1))
            .filter(id => id && !id.startsWith('demo/') && !document.getElementById(decodeURIComponent(id)))
            .filter((id,i,a) => a.indexOf(id) === i)
    })""")
    shot = page.screenshot(animations="disabled", caret="hide", full_page=False)
    info.update({"httpStatus": response.status if response else None, "errors": errors})
    context.close()
    return info, shot


def pixel_difference(a, b):
    from io import BytesIO
    one, two = Image.open(BytesIO(a)).convert("RGB"), Image.open(BytesIO(b)).convert("RGB")
    if one.size != two.size:
        return 1.0
    # Threshold avoids anti-aliasing noise. Compare screenshots in the same CI environment.
    diff = ImageChops.difference(one, two).convert("L").point(lambda x: 255 if x > 35 else 0)
    histogram = diff.histogram()
    changed = sum(histogram[1:])
    return changed / (one.width * one.height)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for path in PAGES:
            for width in (WIDTHS if not path else [390, 1440]):
                key = (path.strip("/") or "home").replace("/", "-") + "-" + str(width)
                try:
                    old, oldshot = visit(browser, BASE, path, width)
                    new, newshot = visit(browser, NEW, path, width)
                    (OUT / (key + "-baseline.png")).write_bytes(oldshot)
                    (OUT / (key + "-candidate.png")).write_bytes(newshot)
                    difference = pixel_difference(oldshot, newshot)
                    row = {"page": path or "/", "width": width, "visualDifference": round(difference, 5),
                           "baseline": old, "candidate": new}
                    RESULTS.append(row)
                    if new["httpStatus"] != 200:
                        FAILURES.append(f"{key}: HTTP {new['httpStatus']}")
                    if new["duplicateIds"] and new["duplicateIds"] != old["duplicateIds"]:
                        FAILURES.append(f"{key}: new duplicate DOM IDs {new['duplicateIds']}")
                    if new["errors"] != old["errors"]:
                        FAILURES.append(f"{key}: JavaScript errors differ from baseline: {new['errors']}")
                    if new["scrollWidth"] > new["clientWidth"] + 2 and old["scrollWidth"] <= old["clientWidth"] + 2:
                        FAILURES.append(f"{key}: new horizontal overflow")
                    if difference > 0.03:
                        FAILURES.append(f"{key}: visual difference {difference:.2%} exceeds 3%")
                    print(f"{key}: screenshot changed {difference:.2%}; errors {len(new['errors'])}")
                except Exception as exc:
                    FAILURES.append(f"{key}: browser check failed: {exc}")
        browser.close()
    (OUT / "results.json").write_text(json.dumps({"results": RESULTS, "failures": FAILURES}, indent=2))
    if FAILURES:
        print("\nREGRESSION FINDINGS:\n" + "\n".join(FAILURES))
        return 1
    print("Chromium screenshot and runtime regression checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
