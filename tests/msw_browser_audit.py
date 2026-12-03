"""Read-only browser regression checks for Waste Infrastructure Intelligence.

Run from repository root with Python Playwright and Pillow installed:
  python tests/msw_browser_audit.py --baseline 51f0b4125994e0dc752665ab1e8d24cbdc789e49
Outputs screenshots and JSON in audit-output/. No deployment or external links are followed.
"""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops

WIDTHS = [320, 375, 390, 768, 1024, 1440, 1920]
PAGES = ["journey", "overview", "chain", "states", "legacy", "atlas", "atlasmap",
         "failures", "nagpurflow", "nagpurcompare", "equipment", "supply",
         "research", "robustness", "economics", "gates", "future", "evidence"]
ROOT = Path.cwd()
OUT = ROOT / "audit-output"
OUT.mkdir(exist_ok=True)
parser = argparse.ArgumentParser()
parser.add_argument("--baseline", required=True)
parser.add_argument("--browsers", nargs="+", default=["chromium", "firefox", "webkit"])
args = parser.parse_args()
report = {"baseline": args.baseline, "candidate": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(), "tests": [], "screenshots": [], "failures": []}

def check(label, fn, context):
    try:
        result = fn()
        if result is False:
            raise AssertionError("condition false")
        report["tests"].append({**context, "test": label, "status": "pass", "result": result})
    except Exception as exc:
        entry = {**context, "test": label, "status": "fail", "error": str(exc)}
        report["tests"].append(entry)
        report["failures"].append(entry)

def snapshot(page, path):
    page.screenshot(path=str(path), full_page=False, animations="disabled")

def diff(before, after):
    with Image.open(before) as a, Image.open(after) as b:
        a, b = a.convert("RGB"), b.convert("RGB")
        if a.size != b.size:
            return {"size_mismatch": True}
        d = ImageChops.difference(a,b)
        pixels = sum(1 for px in d.getdata() if px != (0,0,0))
        return {"changed_pixels": pixels, "pixel_fraction": pixels/(a.width*a.height)}

def run():
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        base = Path(tmp) / "baseline.html"
        base.write_bytes(subprocess.check_output(["git","show",f"{args.baseline}:msw-research/index.html"]))
        candidate = ROOT / "msw-research/index.html"
        report["source_bytes"] = {"baseline": base.stat().st_size, "candidate": candidate.stat().st_size}
        for engine in args.browsers:
            try:
                browser = getattr(p, engine).launch(headless=True)
            except Exception as exc:
                report["failures"].append({"browser":engine,"test":"launch","error":str(exc)})
                continue
            for width in WIDTHS:
                for version, source in [("baseline",base),("candidate",candidate)]:
                    context = {"browser":engine,"width":width,"version":version}
                    page = browser.new_page(viewport={"width":width,"height":900}, device_scale_factor=1)
                    errors=[]
                    page.on("pageerror",lambda exc: errors.append(str(exc)))
                    page.goto(source.as_uri()+"#journey",wait_until="load")
                    check("homepage active",lambda: page.locator("#journey.active").count()==1,context)
                    check("knowledge map present",lambda: page.locator("#research-knowledge-map").count()==1,context)
                    check("homepage map preview present",lambda: page.locator("#india-facility-preview").count()==1,context)
                    check("no duplicate DOM IDs",lambda: page.evaluate("""() => {const ids=[...document.querySelectorAll('[id]')].map(e=>e.id);return ids.length===new Set(ids).size}"""),context)
                    check("no viewport overflow",lambda: page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"),context)
                    shot = OUT / f"{engine}-{width}-{version}-home.png"
                    snapshot(page,shot)
                    report["screenshots"].append(str(shot.relative_to(ROOT)))
                    if version=="candidate":
                        report["screenshots"].append({"browser":engine,"width":width,"home_diff":diff(OUT/f"{engine}-{width}-baseline-home.png",shot)})
                    for target in PAGES:
                        def navigate(target=target):
                            page.goto(source.as_uri()+"#"+target,wait_until="load")
                            return page.locator("#"+target+".active").count()==1
                        check("deep link "+target,navigate,context)
                    # Explicit interactive checks rather than merely testing markup.
                    page.goto(source.as_uri()+"#atlasmap",wait_until="load")
                    def filter_map():
                        btn=page.locator("#atlasmap-type button[data-cat='bio']")
                        btn.click()
                        return btn.evaluate("(e)=>e.classList.contains('chosen')") and page.locator("#atlasmap-graphic svg").count()==1
                    check("facility technology filter",filter_map,context)
                    def select_pin():
                        pins=page.locator("#atlasmap-graphic [data-marker]")
                        if not pins.count():
                            raise AssertionError("no visible pins after filter")
                        pins.first.click()
                        return page.locator("#atlasmap-selected").count()==1
                    check("facility pin selection",select_pin,context)
                    page.goto(source.as_uri()+"#robustness",wait_until="load")
                    def calc():
                        input=page.locator("#r_design")
                        old=page.locator("#robustkpi").inner_text()
                        val=float(input.input_value())
                        input.fill(str(val+100))
                        return page.locator("#robustkpi").inner_text()!=old
                    check("availability calculator updates",calc,context)
                    page.goto(source.as_uri()+"#supply",wait_until="load")
                    def spares():
                        input=page.locator("#s_stock")
                        before=page.locator("#sparekpi").inner_text()
                        input.fill("0" if input.input_value()!="0" else "100")
                        return page.locator("#sparekpi").inner_text()!=before
                    check("spare parts calculator updates",spares,context)
                    page.goto(source.as_uri()+"#journey",wait_until="load")
                    def search():
                        if width<=760:
                            page.locator(".eng-mobile").click()
                        page.locator("#eng-nav-search").fill("trommel")
                        return page.locator("#nav [data-id='equipment']").is_visible()
                    check("keyword search",search,context)
                    def theme():
                        old=page.locator("body").evaluate("(e)=>e.classList.contains('dark')")
                        page.locator("#theme").click()
                        return page.locator("body").evaluate("(e)=>e.classList.contains('dark')") != old
                    check("theme switch",theme,context)
                    check("no uncaught JavaScript errors",lambda: not errors,context)
                    if errors:
                        report["tests"].append({**context,"test":"captured page errors","messages":errors})
                    page.close()
            browser.close()
    (OUT/"report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps({"tests":len(report["tests"]),"failures":len(report["failures"]),"report":str(OUT/"report.json")}))
    # A regression test must distinguish new failures from existing baseline issues.
    # Retain and report both in the artifact rather than claiming an existing defect is fixed.
    baseline_failed = {(x.get("browser"), x.get("width"), x.get("test"))
                       for x in report["failures"] if x.get("version") == "baseline"}
    new_failures = [x for x in report["failures"]
                    if x.get("version") != "baseline" and
                    (x.get("browser"), x.get("width"), x.get("test")) not in baseline_failed]
    preexisting = [x for x in report["failures"] if x.get("version") == "baseline"]
    report["new_regressions"] = new_failures
    (OUT/"report.json").write_text(json.dumps(report, indent=2))
    if preexisting:
        print("Pre-existing baseline issues: " + str(len(preexisting)))
        for x in preexisting[:5]:
            print("BASELINE: " + str({k:x.get(k) for k in ("browser","width","test","error")}))
    if new_failures:
        print("New candidate regressions: " + str(len(new_failures)))
        for x in new_failures[:5]:
            print("NEW: " + str(x))
    return bool(new_failures)

if __name__=="__main__":
    raise SystemExit(int(run()))
