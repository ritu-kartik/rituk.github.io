#!/usr/bin/env python3
"""Conservative, dependency-free security guardrails for a static Pages portfolio.

This is not a vulnerability scanner or a substitute for repository/account security.
"""
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PAGES = [
    "index.html", "engineering-capability/index.html", "in-phase/index.html",
    "moduforge/index.html", "msw-research/index.html",
]
SENSITIVE = [
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"), "private key"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9_]{30,}"), "GitHub token-like string"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{30,}"), "GitHub fine-grained token-like string"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access-key-like string"),
]


class Scan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.errors = []
        self.frames = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("target", "").lower() == "_blank":
            rel = set(a.get("rel", "").lower().split())
            if "noopener" not in rel:
                self.errors.append("external/new-tab link missing rel=noopener")
        if tag == "iframe":
            self.frames += 1
            if not a.get("title"):
                self.errors.append("iframe missing descriptive title")
        for key in ("href", "src", "action", "formaction"):
            value = a.get(key, "")
            if re.match(r"\s*javascript\s*:", value, re.I):
                self.errors.append(f"javascript: URL in {tag}.{key}")


def main():
    issues = []
    for path in PAGES:
        file = ROOT / path
        if not file.is_file():
            issues.append(f"{path}: missing public HTML")
            continue
        text = file.read_text(encoding="utf-8")
        parsed = Scan()
        parsed.feed(text)
        issues.extend(f"{path}: {msg}" for msg in parsed.errors)
        for pattern, label in SENSITIVE:
            if pattern.search(text):
                issues.append(f"{path}: possible embedded {label} (investigate without printing it)")
        # Prevent accidental introduction of executable third-party scripts.
        if re.search(r"<script\b[^>]*\bsrc\s*=", text, re.I):
            issues.append(f"{path}: external script detected; review and allowlist explicitly")
        print(f"Scanned {path}: {parsed.frames} iframe(s)")
    # This is a public GitHub repository: files not deployed to Pages are still
    # visible through GitHub. Scan all checked-in text, not only served pages.
    secret_filename = re.compile(r"(?:^|/)(?:\\.env(?:\\.[^/]+)?|id_rsa|id_ed25519|credentials\\.json|service-account\\.json|[^/]+\\.(?:pem|p12|pfx|key))$", re.I)
    for source in ROOT.rglob("*"):
        if not source.is_file() or ".git" in source.relative_to(ROOT).parts:
            continue
        name = source.relative_to(ROOT).as_posix()
        if secret_filename.search(name):
            issues.append(f"{name}: sensitive-looking filename should not be committed")
        if source.stat().st_size > 5000000:
            continue
        try:
            content = source.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pattern, label in SENSITIVE:
            if pattern.search(content):
                issues.append(f"{name}: possible {label} in public repository")
    for issue in issues:
        print("FAIL: " + issue, file=sys.stderr)
    if issues:
        return 1
    print("Security smoke checks passed (not a comprehensive security audit).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
