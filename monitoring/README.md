# DUNE daily observations

## Running and reading

The [daily workflow](../.github/workflows/daily-search-report.yml) targets **09:00 America/Toronto** year-round. It checks again at 09:17, 12:17, 17:17 and 21:17. GitHub can delay or drop scheduled runs and may disable schedules after 60 days of inactivity in a public repository.

In **Actions → DUNE daily SEO and GEO report → Run workflow**, select `main` and choose a mode.

- `daily` follows the same rules as scheduled runs. It uses the actual Toronto date and time, skips before 09:00 and checks for an uploaded `dune-daily-report-YYYY-MM-DD` from `main` before generating a report. A skipped run can succeed without creating a report.
- `test` runs a separate check at any time. It leaves the official daily report and comparison baseline untouched.

Read the producing run's **Summary** or download the dated artifact for `daily-report.md` and `daily-result.json`. Reports contain public observations only and are retained for 90 days. Earlier `dune-daily-report` artifacts can still supply a baseline. Check its timestamp before interpreting changes. Missing history is explicitly flagged.

```sh
python -m unittest discover -s monitoring -p 'test_*.py' -v
python monitoring/run.py --output daily-report
python monitoring/run.py --output daily-report --baseline prior-report/daily-result.json
```

Runtime: Python 3.12; public checks have no third-party dependencies. The site collector respects inherited proxies and TLS verification, allows only exact-origin public HTTPS GETs to energydune.com, caps bodies at 1 MiB and sitemap pages at 100, uses four page requests concurrently, and refuses external redirects. No search-engine result scraping or AI prompts are sent.

## What is measured

- HTTP response, robots rules, sitemap parsing and canonical URLs.
- Original HTML title, description, language, English/French alternatives and reciprocity, noindex directives, JSON-LD syntax and static readable text.
- Allowed/blocked/unknown URL counts for named search and AI search crawlers. This measures permission only, not actual crawler traffic or citations.
- Page-list changes, visible-text hashes and added/resolved technical findings against the previous available valid observation. CSS-only changes, off-site authority, complete Schema.org semantics, browser speed and Core Web Vitals are not measured.

## Passive security baseline

The Chinese security section reuses the same HTML GETs and adds at most four script GETs. In `daily-result.json`, `security.coverage` and `security.platform` give `ok`, `observed` and `expected` page counts. A missing observation is unknown. Inspect `technical.pages[].security` for individual boolean checks. `security.regressions` counts confirmed changes from true to false on the same URL. Older reports without these fields remain valid.

- `security.status` covers HTTPS 200, the exact early CSP and no-referrer declarations, same-origin script references, absence of inline scripts other than JSON-LD, SHA-384 integrity markers on approved versioned script references and script byte checks, and the fixed enquiry destination on both mail pages only. The two privacy pages load only the local measurement preference control. The two terms pages have no scripts. Only the two mail pages may declare `https://energydune.com/api/enquiries`. Only non-legal pages may connect to `https://energydune.com/api/analytics`. The mail-page CSP has one temporary exception for the DNS transition described below. Update `security_baseline.py` and its tests together with any approved policy or endpoint change.
- `security.platform_status` separately tracks response headers on successful page requests. Positive HSTS max-age, restrictive frame-ancestors or X-Frame-Options, nosniff, and a Permissions-Policy restriction with an empty allowlist count towards coverage. Missing controls are pending. Neither security section changes scheduling, exit codes or delivery.
- `security.assets` verifies the bytes of `/app.js`, `/catalogue.js`, `/quote-state.js` and `/tracking.js` against all observed valid SRI declarations and each SHA-256 version prefix. The only allowed query is the build's `?v=` plus 12 lowercase hex characters. Duplicate references use one GET per file. Conflicting declarations fail without a GET. Redirects, timeouts (5 seconds), absent observations and responses over 256 KiB remain unverified. Only flags, fixed filenames and counts are recorded. An inconsistent asset raises attention, while inconclusive results do not interrupt the report. A coordinated change to both markup and assets needs independent verification against the approved deployment.
- The scheduled workflow also passes `--service-health`. This separate check only GETs `https://energydune.com/api/enquiries/health`, `https://energydune.com/api/analytics/health` and the existing MCP health URL. It disallows redirects and fallback to a different host, and discards response bodies. The static crawler excludes `/api` from sitemap and redirect targets. It records enquiry configuration and rate-limiter readiness, the status of the separate aggregate counter and the expected MCP tool count and limiter readiness under `security.services`. Timeouts and unrecognized responses remain unknown. Update the expected count when adding tools. The monitor does not run JavaScript, submit an enquiry, verify mail delivery, invoke MCP tools or assess vulnerabilities. These checks cannot certify the entire site as secure.

Cloudflare responses explicitly marked as challenges leave the requested content unobserved. A challenged page still raises an access issue. Cached health responses marked HIT, STALE or UPDATING cannot establish current readiness. Ordinary cached HTML and scripts still undergo the full policy and byte comparisons. Check the apex health routes and the published website before enabling this baseline after the domain cutover.

### Temporary DNS transition

Only `/mail/` and `/fr/mail/` must end their CSP with exactly `connect-src https://energydune.com/api/enquiries https://energydune.com/api/analytics https://energydune-enquiries.tonygu0826.workers.dev/enquiries`. Both pages must retain the apex enquiry URL in their metadata. The browser may use the legacy enquiry address only before **2026-12-16T05:00:00Z** and only after a HEAD check confirms HTTP 404 on the old node. This exception provides no general fallback or automatic submission retry.

The monitor verifies the static declaration only. It never performs the browser's HEAD check or sends an enquiry. The apex remains the sole health target for enquiries and analytics. Restore the apex-only CSP baseline alongside the corresponding website release when retiring the exception.

## Publication evidence

The scheduled job uses a full checkout of the public repository with read-only contents access and no persisted credentials. With `--release-check`, `security.publication` compares each tracked public file with its source counterpart. It compares the raw SHA-256 of HTML pages and three discovery files already downloaded with the corresponding Git blobs on gh-pages. The HTML count excludes the custom 404. A source branch ahead of production or an active CDN rollout can legitimately differ. Review the release before drawing conclusions.

The history check compares main, codex/seo-geo-source and gh-pages to their last recorded tips in `technical.release_refs`, falling back to the initial verified release. A missing previous commit or a divergence warrants review. This check cannot prevent branch rewrites or detect changes that are subsequently undone between observations. Missing Git data or a shallow checkout leaves the comparison unknown. Only local object metadata and file bytes are read. No observed branch is checked out or executed by the check.

## Tests, actions and applied improvements

Each run now evaluates the 20 query-to-page mappings, rather than repeating an unexecuted keyword list. Tests cover the approved target, sitemap membership, HTTP, document language, self-canonical, observed index directives, Google/Bing robots permission and a real internal link from another successful page. Missing observations remain unknown; topic clues from metadata/H1 are informational and do not force exact-query text into the site. These are on-site tests, never measured rankings or citation scores.

Only observed problems or concrete editorial opportunities generate actions. Each action carries evidence, a proposed change and a verification criterion; missing account access stays in the data-source status instead of being repeated as a new daily defect. The collector distinguishes metadata changes from visible-body changes. Description length is a display heuristic, not a search-engine requirement.

`optimization-log.json` records applied, source-backed changes with exact publication commits and deployment checks. Every subsequent run checks public HTML for the expected search, Open Graph, Twitter and WebPage descriptions, canonical and language. Records can also specify a title, a unique visible H1 and required internal links. The bilingual homepages, lubricant hubs, industrial oil pages and selection guides use these additional checks. Unexpected differences or unavailable pages become actionable findings. Passing this recheck means the implementation is present; its effect on rankings, traffic and AI citations remains unmeasured until authorized observations exist.

The daily job tests and reports; it does **not** enable unattended production edits. The first applied improvement separated the two About search snippets from visible introductions, preserving exact body bytes and business facts. No content is padded to a word-count target and no product, stock, approval or delivery claims are invented.

Critical technical failures, failed keyword target checks or a confirmed regression in a recorded optimization fail the run after the report is saved. Unavailable search/AI data alone does not fail the technical job or become a zero result.

## Private rankings and AI citations

The daily public artifact covers the technical checks. The separate chat task checks private sources on each run. Never commit or upload credentials, private exports, answers or private reports to this public repository or its Actions artifacts. Keep raw inputs outside the checkout.

Run this command in the private environment to collect query data without crawling the website. Credentials and exports are optional. Missing access, empty responses and errors have separate statuses.

```sh
python monitoring/visibility.py --output private-reports
```

The command writes `visibility.json` and a Chinese `visibility.md` with owner-only file permissions. To collect site totals alongside website checks, run `python monitoring/run.py --output daily-report --private-metrics --private-output private-reports`. Only the private folder receives those totals and query metrics. The public workflow has no search credentials and never calls the private collector.

### Read-only APIs

- Google Search Console needs an authorized service account with read access. Set `GSC_SERVICE_ACCOUNT_JSON` in private runtime secrets. Set `GSC_PROPERTY=sc-domain:energydune.com` for the verified domain property or leave it unset for `https://energydune.com/`. Use a private Python environment with `google-auth[requests]>=2.43,<3`. The only authorization scope used is `webmasters.readonly`.
- [Google Search Analytics](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) checks the 20 US/Canada query and country combinations in `queries.csv`. It requests finalized Web data over seven Pacific dates ending three days ago and compares the preceding seven days. The provider can omit queries for privacy or data limits. This measures average position over impressions. It cannot determine a real-time city rank. The separate `generativeAi` scope measures country-level AI impressions and clicks. Do not add those impressions to Web totals or report them as citation counts.
- With a private `BING_WEBMASTER_API_KEY`, Bing [GetQueryStats](https://learn.microsoft.com/en-us/dotnet/api/microsoft.bing.webmaster.api.interfaces.iwebmasterapi.getquerystats?view=bing-webmaster-dotnet) returns dated top queries across all markets. The collector retains matches for the target terms from the latest two provider snapshots and preserves Bing's average impression position. Never assign these to individual countries. Missing terms may be below the reporting threshold.

### Owner-designated DUNE exports

```sh
python monitoring/visibility.py --output private-reports \
  --gsc-export /private/us.zip --gsc-export /private/ca.zip \
  --bing-ai /private/ai-performance.csv
```

Use only the options for available inputs. Each window is reported separately. Reusing the same export does not create a new observation.

- In Search Console select the DUNE property, Web search, an English CSV export and optionally United States or Canada. The ZIP should contain `Queries.csv`, `Chart.csv` and `Filters.csv`. Exports without a country filter stay global. Unsupported comparison/filter combinations fail closed. Confirm the source property before importing because CSV files cannot authenticate their origin.
- For [Bing AI Performance](https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/) use the site's daily citation totals. Normalize to UTF-8 CSV with `Date,Total Citations` (ISO date and integer count). Optional columns are `Site` and `Cited Pages`. Keep the original export for verification. Missing dates remain gaps. Never combine daily totals, cited pages and grounding-query counts. The total spans Microsoft's supported AI experiences.
- For individual AI answers use source evidence from a fresh web-grounded query, independent of this conversation. Retain platform, mode, date, location if known, exact prompt, answer and citation URLs privately. Separate branded queries, mentions, source panels and inline links to the official domain. No product-specific citation claim can be inferred from another product or an aggregate.

## Daily message

The independently scheduled [ChatGPT/Codex task](codex-daily-task.md) is the sole sender of the Chinese daily update. It targets 09:00 Toronto time even on healthy days. If today's report is missing, it requests a `daily` run on `main` and waits briefly. If GitHub is unavailable or the wait expires, it checks the live site and labels the fallback. Check the task result separately from the GitHub run. Neither platform guarantees exact timing or a recipient read receipt.

## DUNE Phase 1

The [versioned scope](strategy/PLAN.md) and [64-page target map](strategy/pages.csv) complement the original 20 controls. See [daily delivery](codex-daily-task.md) for the private comparison of 300 Google Web pairs and the read-only index rotation. Public strategy checks reuse the same page requests, never search or prompt a model, and keep no full page bodies. Technical or plan failures are surfaced separately from vocabulary gaps. A failed or incomplete observation cannot establish a lost phrase.
