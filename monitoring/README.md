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

Runtime: Python 3.12; public checks have no third-party dependencies. The collector respects inherited proxies and TLS verification, allows only exact-origin public HTTPS GETs to energydune.com, caps bodies at 1 MiB and sitemap pages at 60, uses four page requests concurrently, and refuses external redirects. No search-engine result scraping or AI prompts are sent.

## What is measured

- HTTP response, robots rules, sitemap parsing and canonical URLs.
- Original HTML title, description, language, English/French alternatives and reciprocity, noindex directives, JSON-LD syntax and static readable text.
- Allowed/blocked/unknown URL counts for named search and AI search crawlers. This measures permission only, not actual crawler traffic or citations.
- Page-list changes, visible-text hashes and added/resolved technical findings against the previous available valid observation. CSS-only changes, off-site authority, complete Schema.org semantics, browser speed and Core Web Vitals are not measured.

## Tests, actions and applied improvements

Each run now evaluates the 20 query-to-page mappings, rather than repeating an unexecuted keyword list. Tests cover the approved target, sitemap membership, HTTP, document language, self-canonical, observed index directives, Google/Bing robots permission and a real internal link from another successful page. Missing observations remain unknown; topic clues from metadata/H1 are informational and do not force exact-query text into the site. These are on-site tests, never measured rankings or citation scores.

Only observed problems or concrete editorial opportunities generate actions. Each action carries evidence, a proposed change and a verification criterion; missing account access stays in the data-source status instead of being repeated as a new daily defect. The collector distinguishes metadata changes from visible-body changes. Description length is a display heuristic, not a search-engine requirement.

`optimization-log.json` records applied, source-backed changes with exact publication commits and deployment checks. Every subsequent run reads actual public HTML and rechecks the expected search/Open Graph/Twitter/WebPage descriptions, canonical and language. Unexpected differences or unavailable pages become actionable findings. Passing this recheck means the implementation is present; its effect on rankings, traffic and AI citations remains unmeasured until authorized observations exist.

The daily job tests and reports; it does **not** enable unattended production edits. The first applied improvement separated the two About search snippets from visible introductions, preserving exact body bytes and business facts. No content is padded to a word-count target and no product, stock, approval or delivery claims are invented.

Critical technical failures, failed keyword target checks or a confirmed regression in a recorded optimization fail the run after the report is saved. Unavailable search/AI data alone does not fail the technical job or become a zero result.

## What remains unmeasured

The owner previously reported successful Google verification and Bing import. Those facts do not grant API access. The scheduled report therefore marks Google impressions/clicks/positions and actual AI answers/citations **not measured**, not zero. Public crawling readiness is not a proxy for search rankings, indexing or AI recommendations.

`queries.csv` preserves the 20 US/Canada English/French target queries. Main terms, purchase-intent terms and branded controls remain distinct. A GSC average position is not a live regional search-result rank. Bing's available aggregate statistics are not automatically US/Canada-specific. A model API output is not proof of what the consumer ChatGPT, Copilot, Gemini or Perplexity interface would answer.

## Optional private search data

`sources.py` implements opt-in read-only Google Search Console and Bing Webmaster API collection. **No credentials or source calls are enabled in the public scheduled workflow.** Account keys, tokens, cookies, enquiries and non-public search statistics must not be committed or uploaded to public Actions artifacts.

For a future private deployment:

1. Create a company-controlled Google service account, enable the Search Console API and give its email read-only/restricted access to the verified `https://energydune.com/` property. Bind its JSON as `GSC_SERVICE_ACCOUNT_JSON` in a private runtime, never in code. The adapter uses only `webmasters.readonly` scope. Install `google-auth[requests]==2.43.0` in that runtime.
2. Optionally bind an owner-issued `BING_WEBMASTER_API_KEY` in the private runtime. The adapter uses the official Bing read-only stats endpoint. Reports preserve actual coverage dates and unknown regional scope.
3. Explicitly run a private collection outside the public report directory:

```sh
python monitoring/run.py --output daily-report --private-metrics --private-output private-reports
```

The private JSON is written with restricted file permissions; all API-derived values are excluded from the public Markdown/JSON and logs. The GSC window ends three days before the current Pacific date and compares completed seven-day windows; this does not guarantee Google has finalized every date. Bing missing days are marked incomplete, never filled with invented zeroes. Do not upload `private-reports/` or reuse its credentials as browser/site secrets.

4. For GEO, obtain authorized observations of actual web-grounded answers, with original query, platform/mode, time, language, observed region and citation URLs. Merely letting a crawler through, appearing in `llms.txt`, or being mentioned in a generated model response does not establish real search visibility. No fabricated AI citation score is produced.

## Daily message

The independently scheduled [ChatGPT/Codex task](codex-daily-task.md) is the sole sender of the Chinese daily update. It targets 09:00 Toronto time even on healthy days. If today's report is missing, it requests a `daily` run on `main` and waits briefly. If GitHub is unavailable or the wait expires, it checks the live site and labels the fallback. Check the task result separately from the GitHub run. Neither platform guarantees exact timing or a recipient read receipt.
