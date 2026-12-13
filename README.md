# DUNE ENERGY GLOBAL

Public website: https://energydune.com/ (published from `gh-pages`).

## Daily SEO / GEO observations

[Open daily reports](https://github.com/tonygu0826/dune/actions/workflows/daily-search-report.yml).

GitHub Actions targets **09:00 America/Toronto** daily, with retries at 09:17, 12:17, 17:17 and 21:17. Scheduled and manual `mode=daily` runs skip generation before 09:00 or once today's official report exists on `main`. Use `mode=test` to check the workflow without replacing the daily report or its baseline.

Open the run's **Summary** for the Chinese report or download `dune-daily-report-YYYY-MM-DD` for Markdown and JSON. Artifacts are kept for 90 days. Missing comparison history is flagged. Critical findings fail the run after the report is saved.

The [approved Phase 1 plan](monitoring/strategy/PLAN.md) covers 300 SEO phrases and 100 GEO questions across 60 commercial pages, with four legal pages monitored separately. Each report retains the 20 original target-page tests, flags evidence gaps and rechecks published optimizations. The About search-summary improvement is implemented and tracked separately from its unmeasured ranking or AI-citation effects. Daily automatic production rewriting is not enabled.

This workflow uses public GET requests only. It does not modify the site or send enquiries. It has no Google, Bing, mail or AI credentials, and does not publish private search statistics. A [private collector](monitoring/README.md#private-rankings-and-ai-citations) checks Google and Bing query positions, Google AI search traffic and Bing AI Performance exports when authorized data is available.

One separately configured [ChatGPT/Codex task](monitoring/codex-daily-task.md) targets 09:00 Toronto time and posts a Chinese update every day, including days with no issues. If the report is missing, the task requests a catch-up run or checks the live site directly. Platform queues can delay generation or posting. A successful GitHub run alone cannot confirm message delivery.

See [monitoring setup and measurement limits](monitoring/README.md).
