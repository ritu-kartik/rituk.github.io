#!/usr/bin/env python3
"""Dependency-free static smoke checks for the GitHub Pages site.

This intentionally does not claim browser behavior, visual equivalence, or
complete JavaScript/CSS correctness.
"""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PAGES = [
    "index.html",
    "msw-research/index.html",
    "in-phase/index.html",
    "moduforge/index.html",
    "engineering-capability/index.html",
]


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.links = []
        self.scripts = []
        self._script = None
        self._script_type = None
        self._script_id = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        if tag in ("a", "link", "script", "img", "iframe"):
            for key in ("href", "src"):
                if attrs.get(key):
                    self.links.append((tag, key, attrs[key]))
        if tag == "script":
            self._script = []
            self._script_type = attrs.get("type", "")
            self._script_id = attrs.get("id", "")

    def handle_data(self, data):
        if self._script is not None:
            self._script.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._script is not None:
            self.scripts.append((self._script_type, self._script_id, "".join(self._script)))
            self._script = None


def check_page(path: str) -> list[str]:
    errors = []
    page = ROOT / path
    if not page.is_file():
        return [f"{path}: missing page"]
    parser = PageParser()
    parser.feed(page.read_text(encoding="utf-8"))
    parser.close()
    ids = set()
    for value in parser.ids:
        if value in ids:
            errors.append(f"{path}: duplicate DOM id {value!r}")
        ids.add(value)

    for tag, attr, raw in parser.links:
        url = urlsplit(raw)
        if url.scheme or url.netloc or raw.startswith(("mailto:", "tel:", "data:", "javascript:")):
            continue
        if raw.startswith("#"):
            fragment = unquote(url.fragment)
            # The homepage uses an intentional client-side demo router.
            if fragment and fragment not in ids and not fragment.startswith("demo/"):
                errors.append(f"{path}: missing fragment target #{fragment}")
            continue
        target = (page.parent / unquote(url.path)).resolve()
        if not target.is_relative_to(ROOT.resolve()):
            errors.append(f"{path}: relative link escapes repository: {raw}")
        elif not target.exists() and not (target.is_dir() and (target / "index.html").exists()):
            errors.append(f"{path}: missing local {tag} {attr}: {raw}")

    for idx, (kind, script_id, source) in enumerate(parser.scripts, 1):
        if kind == "application/json":
            try:
                json.loads(source)
            except json.JSONDecodeError as exc:
                errors.append(f"{path}: invalid embedded JSON ({script_id}): {exc}")
        elif kind in ("", "text/javascript", "module") and source.strip():
            with tempfile.NamedTemporaryFile(mode="w", suffix=".js", encoding="utf-8") as temp:
                temp.write(source)
                temp.flush()
                try:
                    result = subprocess.run(
                        ["node", "--check", temp.name], capture_output=True, text=True,
                        check=False, timeout=20,
                    )
                except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
                    errors.append(f"{path}: JavaScript syntax check unavailable: {exc}")
                else:
                    if result.returncode:
                        errors.append(f"{path}: inline script {idx} failed node --check: {result.stderr.strip()[:500]}")
    return errors


def main():
    failures = []
    for path in PAGES:
        issues = check_page(path)
        failures.extend(issues)
        print(f"{'FAIL' if issues else 'PASS'} {path}: {len(issues)} issue(s)")
    if failures:
        print("\n" + "\n".join(failures), file=sys.stderr)
        return 1
    print("Static smoke checks passed. Browser/visual regression tests are still required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
