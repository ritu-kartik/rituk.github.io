# Waste Infrastructure Intelligence — engineering audit

Baseline: main at 51f0b4125994e0dc752665ab1e8d24cbdc789e49. Scope: msw-research only; portfolio and other applications inspected for repository context, not changed. No deployment or merge authorized.

## Findings

| Severity | Finding | Status |
|---|---|---|
| High | Legacy presentation code removed source URLs, table source columns, chart notes and model assumptions | Broad destructive passes removed in candidate; runtime verification pending |
| High | Accumulated runtime DOM transformations may conflict | Remaining architectural risk; do not remove blindly |
| Medium | Identical embedded India map PNG stored twice | Deduplicated; exact data URI preserved |
| Medium | Duplicate navigation search handlers | Reduced to one |
| Medium | Superseded map initialized before replacement | Remaining; deletion deferred pending browser tests |
| Medium | Fifteen static CSS blocks plus dynamically appended CSS | Preserved verbatim; consolidation deferred pending visual baseline |
| Medium | Large single-file app with data and rendering coupled | Remaining; separation requires runtime baseline |
| Medium | Dynamic HTML and source URL interpolation | Review pending; no demonstrated exploit |
| Medium | No browser regression suite previously present | Added test-only Playwright harness and PR workflow |
| Low | Legacy presentation wording and styling | Deferred under preservation requirement |

## Actual static checks

All dashboard JavaScript parsed successfully before and after using the JavaScript Function constructor. Two identical embedded PNG strings became one, with exact original bytes retained. Static CSS blocks are byte-for-byte unchanged. Original map, model, evidence and calculator identifiers retained. Dashboard source length changed from 1,006,286 to 780,229 characters (22.46% reduction); this is not a network or browser speed measurement. No numerical dataset or model formula deliberately changed.

Repository inventory: index.html, msw-research/index.html, engineering-capability/index.html, in-phase/index.html, moduforge/index.html, assets/ritu-share-card.svg and .github/workflows/deploy.yml. Existing deployment triggers on main pushes or manual dispatch; new audit workflow is PR-only and read-only, with no deployment job.

## Validation boundary

Local Chromium and Playwright exist but the environment cannot resolve github.com, so the complete repository could not be cloned into the browser runtime. No browser baseline screenshots, console readings, timing measurements or responsive test results have been obtained in this session. The PR-only audit runs the baseline and candidate at 320, 375, 390, 768, 1024, 1440 and 1920 px in Chromium, Firefox and WebKit, capturing screenshots, pixel differences and interaction checks. WebKit is not a claim of testing Safari itself. External links, accessibility conformance, HTML/CSS validator and performance benchmarks are not comprehensively verified. Source notes restored may intentionally alter page length; screenshot differences must be reviewed. Do not merge until candidate failures and significant regressions are resolved. Full code architecture migration is deferred, not represented as completed.

Run locally: install Python Playwright and Pillow, install browser binaries, and execute python tests/msw_browser_audit.py --baseline 51f0b4125994e0dc752665ab1e8d24cbdc789e49. The test script writes audit-output/report.json and screenshots. No test outputs are committed.
