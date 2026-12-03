from pathlib import Path
import json
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
HOME = (ROOT / "index.html").read_text(encoding="utf-8")


class DemoSandboxTests(unittest.TestCase):
    def test_sandbox_restricts_origin_and_navigation(self):
        match = re.search(r'<iframe\b[^>]*id="demoFrame"[^>]*>', HOME)
        self.assertIsNotNone(match)
        tag = match.group()
        allowed = set(re.search(r'sandbox="([^"]+)"', tag).group(1).split())
        self.assertIn("allow-scripts", allowed)
        self.assertNotIn("allow-same-origin", allowed)
        self.assertNotIn("allow-top-navigation", allowed)
        self.assertNotIn("allow-forms", allowed)

    def test_storage_bridge_is_scoped(self):
        for token in ("event.source!==frame.contentWindow", "event.origin!=='null'",
                      "activeKey!==msg.key",
                      "safeValue=normalizedDemoValue(activeKey,msg.value)",
                      "raw.length>30000",
                      "savedLiteral=JSON.stringify(initial).replace(/</g"):
            self.assertIn(token, HOME)

    def test_embedded_demos_have_expected_script_shape(self):
        match = re.search(r'<script id="embeddedDemoData" type="application/json">([\s\S]*?)</script>', HOME)
        self.assertIsNotNone(match)
        demos = json.loads(match.group(1))
        self.assertEqual(len(demos), 6)
        for name, html in demos.items():
            self.assertEqual(html.count("<script>"), 1, name)
        self.assertIn("localStorage.getItem('eat-pune-v1')", demos["food-tinder"])
        self.assertIn("localStorage.getItem('tidify_demo_bookings')", demos["tidify"])


if __name__ == "__main__":
    unittest.main()
