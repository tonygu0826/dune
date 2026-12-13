# DUNE website maintenance

The approved growth plan is [main · monitoring/strategy/PLAN.md](https://github.com/tonygu0826/dune/blob/main/monitoring/strategy/PLAN.md). Check that plan and the current remote heads before a release. Phase 1 uses the existing bilingual pages and tracks 300 search phrases, 100 questions and the original 20 tests. Check the matching targets in main when a URL or title changes. The plan records candidate demand, not product availability. Defer phase 2 expansion and paid research until requested by the owner.

Keep the EN/FR design, language pairing, existing enquiry and analytics targets, mail, MCP, DNS and deployment paths. Never publish prices or price markup, invent commercial claims, or copy supplier terms. Keep product specifications traceable to the approved data sheets. Retain working links through the product directory, comparisons, PDFs and enquiry list.

Build from site/ and tools/. Run tools/build_site.py --check, tools/check_seo.py, and the offline tools/check_enquiries.py. Check the exact latest gh-pages parent with tools/verify_release.py, preserve its verified recovery archive and publish only the reviewed public file delta. Never publish internal planning or credentials to Pages. For production checks block writes, use DNT, and do not submit forms. Reconcile any subsequent release with newer commits instead of overwriting them.
