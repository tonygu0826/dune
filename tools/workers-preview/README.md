# DUNE static preview

These tools reproduce and check an isolated Cloudflare Workers Static Assets preview of the public GitHub Pages release at `c6ac578`. They do not upload assets, create routes or change settings. Run from the repository root with Python 3.12 and the pinned commit available.

```sh
set -eu
git fetch origin gh-pages
tmp=$(mktemp -d)
mkdir "$tmp/site"
git archive c6ac578a3ac23a993708c1f2e316c9717c3a4914 | tar -xf - -C "$tmp/site"
python3 tools/workers-preview/package_preview.py "$tmp/preview" --name "$PREVIEW_NAME"
python3 tools/workers-preview/check_preview.py "$tmp/site" "$PREVIEW_ORIGIN" "$tmp/check.json" --preview-robots "$tmp/preview/assets/robots.txt"
```

Use a dedicated `PREVIEW_NAME` beginning with `energydune-static-check-` and set `PREVIEW_ORIGIN` to its HTTPS workers.dev origin. Pass `--local-only` to the checker to validate the exported site without an HTTP request. The preview is published separately. Always review new releases before changing the pinned commit.

The package drops the GitHub hosting controls, replaces robots.txt for the preview and emits static routing rules. The rules preserve trailing-slash directory links and the four original legal page URLs. Test headers request no indexing, block external connections and prevent native submissions from the two mail pages. Product selection can navigate to the local enquiry page. The deployment needs no code execution, customer data, API bindings, production routes, or secrets.

Never attach these preview settings to a live hostname. Keep the existing local form regression suite for mocked submission tests. A working preview does not verify real email delivery.
