# DUNE daily report task instructions

Lead with the [private US and Canadian buyer comparison](buyer-report.md) after urgent alerts. Keep private observations out of the public checks.

Use one native ChatGPT/Codex task scheduled daily at **09:00 America/Toronto**. Post one Chinese update for the Toronto date even when no issues are found. GitHub archives the report. It does not send this message. Platform queues may delay either step.

1. Check the [daily workflow](https://github.com/tonygu0826/dune/actions/workflows/daily-search-report.yml) for today's `dune-daily-report-YYYY-MM-DD` from `main`. Verify the Toronto date and observation time in `daily-result.json`. Ignore tests and skipped runs. A failed run may still contain a valid report with critical findings.
2. If today's report is missing and no daily run is underway, request `daily-search-report.yml` on `main` once with `mode=daily`. Give the existing or new run a limited time to finish, then recheck the dated artifact. Never use `mode=test` for the daily message.
3. If GitHub is unavailable or the wait expires, perform a fresh read-only check of https://energydune.com/ and label it “降级采集”. Explain any delay, missing data or collection failure. Never present a previous report as today's findings.
4. Do not submit forms, create another schedule or send a second update when a late artifact arrives. Do not claim receipt without confirmation.

In a private runtime, run `python monitoring/visibility.py --output <private-directory>` from the main branch. Read the fresh JSON and check the reporting dates. Use explicitly designated DUNE exports or authorized dashboard connections when available. Do not include uploads, keys, answers or metrics in public Actions. If this step is blocked or times out, post the technical findings and identify the missing evidence.

Include the following in the update.

1. Observation date/time and report/run link; US/Canada, English/French scope.
2. Public website technical findings and important changes from the last valid snapshot. Describe missing history accurately.
3. Google/Bing actual impressions, clicks and average position only if a company-authorized read-only source is available, with the measured data dates and lag. Otherwise state “未测／数据未接入”. Do not equate technical accessibility, ownership verification or submitted sitemaps with indexing or rankings.
4. Report Google generative AI impressions and clicks separately from Bing AI Performance citation totals. Attribute specific products only with direct evidence. For answer-level checks, use the original prompt, observed answer and actual citation URLs. Keep brand mentions, source panels, inline citations and recommendations distinct. Otherwise state “未测／无实际答案观测源”.
5. Include 网站安全 from the same day's security section. Separate HTTPS, CSP, referrer policy, script origin, integrity declarations, byte verification, and both enquiry targets from platform header coverage. Read security.publication for source, live byte and Git history comparisons. Flag any difference for review, including in-progress deployments. Call out regressions, gaps, or unavailable data. Read security.services for the public enquiry and MCP health indicators. If absent, mark them unverified. Health never proves message delivery. Check the Pages source, HTTPS enforcement, branch protections and latest recovery job privately when authorized. Never publish account data or create test enquiries.
6. Include the previous completed Toronto day from the private [aggregate counters](private-sales.md) when authorized. Keep these metrics out of public Actions and never read or report contact details.
7. Include AI 抓取监测. Check technical.crawler_access and technical.ai_access for the public pages, all five feeds, API and third-party exclusions, conflicting content signals and changes in findings. In the private chat only, add the previous Toronto day's [aggregate crawler activity](ai-counts.md). Keep observed requests, crawl rules, AI impressions and verified citations separate. If the private lookup fails, report the gap and continue the daily update.
8. Up to three actionable priorities, derived from evidence, not automatic filler or content invention.

Use `lubricants` and `lubrifiants` plus the queries in monitoring/queries.csv; distinguish branded controls from nonbranded procurement queries. Do not invent positions, treat missing access as zero, expose credentials or customer data, publish private metrics to public artifacts, change content or buy monitoring services without authorization.

## Agreed Phase 1 additions (2026-12-13)

Keep the original task, the Toronto schedule, the 20 controls and all existing private and security checks. Read [the approved plan](strategy/PLAN.md). Use the public JSON strategy.banks for 300 unique keyword targets and 100 question targets. For each set distinguish technical checks, matched evidence, missing groups, unknowns and comparable changes. Report coverage of the original 64 paths, 60 commercial and four policy pages. A matched row establishes neither a complete answer nor a ranking, citation, or supplier commitment.

Privately check the four fixed Google priority URLs plus the six rotating URLs in strategy.inspection_batch using only free OpenSEO inspect_urls for the verified domain. Check exact host and sitemap membership first. When an archive is pending, derive the same URLs with strategy_check.inspection_batch(strategy_check.load()[0]['paths'], toronto_date). The extra six rotate over ten days. Keep the two denominators separate. Do not extrapolate the sample to the entire site.

Use existing unfiltered final Google Web performance data, dimensions country/query, startRow 0. For each of two adjacent complete seven-day PT windows, keep only the authorised energydune.com OpenSEO result object or ordered array of its pages in the new private temporary directory outside Git. Pass newest and previous files together to monitoring/visibility.py using --openseo-web CURRENT.json PREVIOUS.json. Read google_strategy from the private output. Report matched terms and important changes by market and brand separately. Never impute missing positions. Do not upload these files or expose raw rows. If the data or runtime is unavailable, preserve delivery and flag missing observations. Existing ranking and citation samples stay labelled with their actual dates. No new samples or credits.
