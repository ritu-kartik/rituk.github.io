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
The original security changes were merged in PR #3 and deployed successfully. The follow-up changes to secret-file checks and input-path regression coverage are proposed separately in PR #4; these are not yet published.


## Follow-up engineering review (2026-12-03)
- The parent-facing demo iframe is now sandboxed without `allow-same-origin`, `allow-forms`, or `allow-top-navigation`. This is the critical origin separation: mini-demo JavaScript cannot directly read the parent's DOM, origin storage, or privileged APIs.
- The two legacy demo storage keys have a small parent-side postMessage bridge. Messages are accepted only from the current iframe window with opaque origin `null`, matching the active demo's allowlisted key, and only after normalization. Tidify data is constrained to machine indices 0–2, seven fixed time slots and ISO-shaped dates; Food Tinder lists are bounded strings. Saved values are HTML-script escaped before constructing `srcdoc`.
- Browser tests now cover all seven demo routes, iframe parent-DOM isolation, actual saved choices/bookings, malicious persisted HTML, and an initial dashboard fragment/search injection probe.
- Source-level DOM injection review: the research dashboard has many `innerHTML` and `insertAdjacentHTML` renderers, but examined free-text inputs (`recordsource`, `failurefilter`, `plantsearch`, atlas and navigation search) do not feed raw user input to HTML renderers. The source field only gates chart updates and searches filter fixed data. The page's hash is used to select known section IDs. These are scoped findings, not a formal proof that all 780 KB of code is XSS-free.
- Deployment pipeline actions and the research audit workflow use immutable SHA references; checkout credentials are not persisted. Removed manual `workflow_dispatch` from Pages deployment so publication starts only from a push to `main`.

## Required owner-side GitHub configuration
The GitHub API reports `main` is **not protected**, and the rulesets collection is empty as of this review. This is the remaining highest-priority repository risk.

1. [Repository settings: Branches](https://github.com/ritu-kartik/rituk.github.io/settings/branches): add a rule targeting `main`; require pull requests and successful status checks, block force pushes and deletion. If acting as the sole maintainer, a mandatory second-person approval can make merging impractical; choose review requirements accordingly.
2. [Repository settings: Environments](https://github.com/ritu-kartik/rituk.github.io/settings/environments): restrict the `github-pages` deployment environment to `main`, so alternate branches cannot publish.
3. [GitHub account security](https://github.com/settings/security): enable a passkey/security key and 2FA; review sessions, access tokens, authorized apps and SSH keys.
4. [Repository settings: Pages](https://github.com/ritu-kartik/rituk.github.io/settings/pages): verify the publishing source is GitHub Actions and HTTPS is enforced.
5. Enable GitHub vulnerability reporting and secret scanning alerts where available. Review repository collaborators and third-party GitHub Apps for unnecessary access.

This integration can edit repository files and workflows, but cannot change protected-branch, environment, or account security settings. Their successful application **has not been verified**.

## Scope of security claim
No security audit can guarantee an invulnerable site. A static site has no application password store or server-side database to compromise, but a stolen GitHub account or a malicious deployment could still replace its public content. The deployed site needs monitoring and security updates when new code or external services are added.


## Follow-up review: 2026-12-03

- Confirmed from the GitHub API that security PR #3 is merged, and that a subsequent GitHub Pages deployment completed successfully.
- **Concrete defect corrected in PR #4:** the filename pattern in `tests/security_smoke.py` used excess backslashes; its regex did not detect ordinary `.env` and credential filenames as intended. Added dedicated positive and negative unit tests.
- The security test workflow previously ran on pull requests and only the old security branch, not ordinary pushes to production. PR #4 changes it to also run on `main` pushes.
- Expanded Chromium regression probes to send markup-shaped input through the dashboard location and source fields and the In Phase view URL. These are safeguards against regression; a static source review found no confirmed direct user-input-to-HTML execution route in those fields.
- GitHub repository rulesets list was empty when checked. The integration's branch-protection endpoint returned HTTP 403, so actual branch-protection settings could **not** be independently verified on this pass. Account 2FA/passkey status is likewise inaccessible.
- Security-critical owner actions remain: [configure a main branch ruleset](https://github.com/ritu-kartik/rituk.github.io/settings/rules), [limit github-pages deployments to main](https://github.com/ritu-kartik/rituk.github.io/settings/environments), and [review account authentication and authorized access](https://github.com/settings/security). Require passing `security-smoke` and `demo-browser` checks in the ruleset if offered; add protection to the research audit check as appropriate. Do not claim these controls are enabled until verified.
