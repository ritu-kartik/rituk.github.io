# Portfolio security hardening audit — 2026-12-03

## Scope and threat model
Public, static GitHub Pages portfolio. The primary practical risks are repository/account takeover and malicious deployment, accidentally publishing private files or tokens, unsafe embedded HTML/JavaScript, malicious links, and browser-side injection. There is no application server, user login, or private database in the inspected site. **No static website can be guaranteed hacker-proof.**

## Findings grounded in inspected source
- The current deployment workflow uploads the entire checkout directory with `path: .`. This can unintentionally publish repository test files or future non-site files. **Fixed in this branch:** explicit allowlist of HTML pages and `assets/` into `_site/`; no `.github/` or `tests/` in the deploy artifact.
- Existing deployment uses limited `contents: read`, `pages: write`, and `id-token: write` permissions, which are appropriate for GitHub Pages; retained.
- The homepage uses six embedded HTML mini-demos loaded into an `iframe` via `srcdoc`, plus a local engineering-capability page. **Addressed in this branch:** the iframe now has an opaque-origin sandbox with script, download and popup capabilities, but without same-origin, form submission, or top-level navigation permissions. Two embedded demos retain their existing saved preferences through a parent-mediated, allowlisted storage bridge. The parent checks the sender window, opaque origin, active demo key and payload length. Browser verification remains necessary for all demo flows.
- Homepage and research dashboard generate HTML with `innerHTML`. Some generated markup is static data and some is derived from application state. No exploitable injection has been demonstrated. Audit every data path before claiming XSS safety; prefer `textContent` for text.
- The site currently uses inline JavaScript and inline event handlers. A strong CSP disallowing inline scripts would break the site. GitHub Pages does not expose arbitrary custom HTTP response headers through the repository; a meta CSP is not equivalent to all response-header protections. **Do not add a misleading or breaking CSP without refactoring and browser validation.**
- All inspected `target="_blank"` anchor tags already contain `rel="noopener"`. No `javascript:` URLs or external `script src` tags were found in the five public HTML pages.
- No GitHub token-like, AWS access-key-like, or PEM private-key marker was found in the inspected public HTML. This is only a limited pattern scan, not secret-history analysis.

## Changes in this branch
1. Build a minimal `_site` directory containing only five public HTML pages, assets and `.nojekyll` before publishing.
2. Keep least-privilege GitHub Pages permissions and turn off persisted checkout credentials.
3. Run `tests/security_smoke.py` before deployment; check all five HTML pages for a small set of accidental secret markers, unsafe new-tab links, JavaScript URLs and unreviewed external scripts.
4. Run the same guardrails on pull requests and branch pushes.

## Validation and limitations
- Static security checks must pass in CI before this is merged.
- Compare deployed routes and asset loads before/after the allowlist change; run browser regression tests.
- This does not include a penetration test, complete dependency scan, Git history secret scan, automated XSS fuzzing, or account configuration review.
- GitHub Pages TLS and platform controls are managed by GitHub, not by repository HTML.
- Account security settings must be reviewed manually: passkey or security key + 2FA, authorized GitHub apps, minimal collaborators, branch protection/rulesets requiring review and CI, and GitHub Pages deployment environment protection where available.
- Do not publish secrets in client-side HTML/JS. Anything sent to a browser is public.

## Release decision
Security changes, including demo sandboxing, remain on a separate branch and draft PR for review. No deployment or merge has been performed by this audit.
