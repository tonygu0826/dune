# DUNE production static assets

The reviewed source is in GitHub. This branch adds packaging only. No push triggers a Cloudflare deployment. Never use the preview bundle in production.

* Source revision is `7c8cad15d42ccbb1b1e0489d0e1f609a90feb0c8` on the source branch.
* The published file tree is pinned to `c6ac578a3ac23a993708c1f2e316c9717c3a4914` on gh-pages. To prepare the next revision, verify the new public tree against the reviewed source, update the pin and review the diff, including changes to the public inventory.
* In a clone of this branch with the pinned commit available, run `python3 tools/workers-production/package_release.py ../dune-production`. Use a new output directory outside the working tree. Compare the resulting checksums with the release manifest. No account credentials are needed to build.
* Deploy only the generated static assets and their routing and header metadata to the production static Worker. The parent directory, checksum manifest, Git files and site-generation tools must stay private to the build process. Use the generated Wrangler configuration for the assets and keep existing zone routes managed separately. Check any proposed changes to triggers before publishing. No Worker script, subdomain, secrets, database or mail bindings are required.
* Validate the release header, full file hashes, bilingual page and form navigation, original robots policy, sitemap, legal URLs, PDF content, custom 404, redirects and service health. Keep the more specific API route intact. Test form submissions with offline mocks only.
* Back up the last healthy production package, its version ID and relevant domain settings before a release. Restore verified assets first for content issues. A Worker version rollback does not restore DNS or routes. Never send traffic to an origin with an invalid certificate.
