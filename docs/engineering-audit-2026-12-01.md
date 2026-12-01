# Portfolio engineering audit — 2026-12-01

## Scope and baseline
Repository: ritu-kartik/rituk.github.io
Baseline commit: 51f0b4125994e0dc752665ab1e8d24cbdc789e49
This report is a preliminary source inspection, **not** a completed browser regression audit. Production branch is unchanged.

## Inventory
- index.html (340,154 bytes)
- msw-research/index.html (1,006,963 bytes)
- in-phase/index.html (36,532 bytes)
- engineering-capability/index.html (11,288 bytes)
- moduforge/index.html (10,284 bytes)
- assets/ritu-share-card.svg
- .github/workflows/deploy.yml

## Findings
| Severity | Finding | Evidence | Recommendation |
| --- | --- | --- | --- |
| Medium (requires runtime confirmation) | Dashboard dynamically generates navigation and section IDs | Text matches for journey/failures/facilitymap/contributions occur in JavaScript; these are not evidence of duplicate DOM IDs | Verify runtime DOM IDs in browser before modifying |
| Medium | Inline event handlers | 21 onclick attributes in index.html and 46 in msw-research/index.html | Inventory behavior and gradually replace only with tested listeners |
| Medium | Override complexity | 81 !important occurrences in index.html | Review cascade and remove only demonstrably redundant declarations |
| Medium | Fragmented styling | 15 style blocks in dashboard; 4 in In Phase | Preserve cascade order if consolidating |
| Medium | Large single-document dashboard | 1,006,963 bytes | Profile load/render costs before extracting assets |
| Low | Single-file application structure | CSS and JS embedded in pages | Consider modularization only if test coverage supports it |

## Deployment
The workflow .github/workflows/deploy.yml deploys on push to main and manual workflow_dispatch. The audit branch is not automatically deployed by the push trigger.

## Refactoring and test infrastructure added
- Consolidated the In Phase (4 → 1), ModuForge (2 → 1), and research dashboard (15 → 1) stylesheet blocks without changing declaration order.
- Added tests/static_smoke.py to inspect actual parsed HTML IDs, local links, embedded JSON and JavaScript syntax.
- Added a pull-request/branch GitHub Actions smoke-test workflow; successful static CI runs observed.
- Added Chromium screenshot/runtime baseline comparison with independent local servers for main and audit branch, screenshot artifacts, JS error comparison, overflow detection, and seven homepage viewport widths. Browser CI execution is still pending verification.
- The earlier claim of six duplicated dashboard IDs was a false positive caused by matching JavaScript source text as HTML; this report corrects that claim.

## Validation status
- GitHub repository access: confirmed.
- Source file inventory: confirmed.
- Static counts: completed for all five HTML pages; duplicate ID findings from source regex were not confirmed in actual HTML DOM.
- Browser screenshot baselines: automated workflow added; final results not yet verified.
- Browser console: NOT tested.
- Playwright/mobile viewport tests: automated workflow added; final results not yet verified.
- HTML/CSS/JS linters: NOT performed. Static smoke script added but execution results not yet verified.
- Accessibility audit: NOT performed.
- Performance measurements: NOT performed.
- Regression testing: NOT performed.

## Required before behavior-changing refactor
1. Capture baseline screenshots and interaction inventory in a browser-enabled environment.
2. Determine which repeated IDs are in active DOM versus inert templates/SVGs.
3. Establish smoke tests for navigation, embedded demos and dashboard interactions.
4. Make narrowly scoped changes and compare visual and functional results.
5. Open a draft PR only after a verified change exists.

No claim of production readiness or zero regression is made.
