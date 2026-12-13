# DUNE maintenance

Start with [the approved roadmap](monitoring/strategy/PLAN.md). The current scope is Phase 1, version DUNE-P1-2026-12-13-v1. Keep the original 20 controls independent of the approved 300 SEO phrases and 100 GEO questions. Verify actual Google indexing separately from HTML and AI evidence. Record explicitly requested changes to scope and preserve the original baseline. Do not start later phases or paid research automatically.

Use main for monitoring, codex/seo-geo-source for website source and gh-pages for its public build. Preserve the existing EN/FR design, no-price rule, domain, Cloudflare, mail, analytics, MCP, and deployment permissions. Preserve unrelated scheduled maintenance. Keep all private search, analytics and enquiry data out of Git and Actions. Do not send real enquiries or telemetry when testing.

Run python3 -B -m unittest discover -s monitoring before publishing. Validate a deployed report using the isolated mode=test on main. Preserve the existing Toronto 09:00 report and single conversation delivery.
