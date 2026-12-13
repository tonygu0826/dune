# DUNE apex API gateway

This module delegates to the two existing Workers through Cloudflare service bindings in the same account. It has no secrets, database, queue, public upstream fetch, fallback, retry loop, analytics or application logs. The production Wrangler configuration declares only the HTTPS API route. The workers.dev hostname and preview URLs are disabled. Account-level infrastructure logs and the existing services' own policies are separate.

| HTTPS path on energydune.com | Methods | Service | Internal path |
| --- | --- | --- | --- |
| `/api/enquiries` | HEAD | gateway only | 204 with no body, no downstream call |
| `/api/enquiries` | POST, OPTIONS | energydune-enquiries | `/enquiries` |
| `/api/analytics` | POST, OPTIONS | energydune-insights | `/events` |
| `/api/enquiries/health` | GET, HEAD | energydune-enquiries | `/health` |
| `/api/analytics/health` | GET | energydune-insights | `/health` |

Keep these exact paths, including case. The gateway rejects extra query strings, trailing slashes and other hosts. The temporary test host is described below. Neither backend checks the target hostname. Insights requires HTTPS with an empty query. Using the fixed `https://energydune.com` origin on the bound request does not dispatch to the public website.

## Local checks

Use Node.js 24 and run `node --test worker.test.mjs` here. The suite mocks both bindings and blocks public fetch. No package installation is needed. The existing repository's Wrangler installation can run `wrangler deploy --dry-run` to validate the bundle offline. When using workerd, pick a release supporting the configured compatibility date. Local simulator tests can use the latest date their binary supports, with the difference documented.

The production request body is streamed once. The two services retain their own validation, quotas, sender configuration, databases, original request IDs and success semantics. Redirects and failed binding calls never trigger a retry. A timeout is ambiguous. Retry an unchanged enquiry only with its existing request ID. Never configure caching or replay on these routes.

### Identity and privacy

* Pass only Origin, preflight method and headers, body type, encoding, size, DNT and Sec-GPC. The gateway forwards country metadata for the existing region buckets. Credentials, referrers, arbitrary forwarded headers and user-supplied IP hints are excluded. Analytics retains the service's rejection of Cookie and Authorization.
* Both downstream rate limiters use `CF-Connecting-IP`. The gateway copies the edge-provided value and sets `X-Real-IP` to the same value for runtimes that derive one from the other. When missing, the gateway never reconstructs it from caller hints. The original services then have shared fallback buckets if the platform supplies no identity.
* Use direct edge traffic and same-account service bindings. Do not put an untrusted Worker in front of the gateway. A public cross-zone subrequest can change rate-limit identity. Local binding tests cannot establish the production edge transform settings. Check that no transform removes visitor IP headers. To confirm isolation without real data, use isolated staging service replicas and synthetic traffic from two distinct egress addresses. Compare limiter outcomes at the same edge location without logging or returning addresses. Avoid bursts against live bindings.
* Retain `credentials: 'omit'` on the site and send the usual Origin. The analytics service accepts only `https://energydune.com`. Enquiries also accepts the www origin. The gateway never fabricates a browser origin or adds independent CORS grants. The analytics service supports GET health only.

## Temporary checks (inactive in production)

For the original preflight the test hostname was `energydune-apex.tonygu0826.workers.dev`. It accepts health requests and preflights. For POST it permits only an exact `application/octet-stream` probe, drops the entire body and removes body length and encoding. The existing services reject this type before writing. Regular form JSON or analytics text receives 403 locally. Do not use private or valid payloads. The bindings still target real services and each enquiry POST can consume a rate-limit slot.

After a separately authorized staging deployment, an operator can run the following checks. Expect 200 on both health requests, 204 on allowed preflights and 415 on the empty wrong-type POSTs. Use no follow-redirect or retry flags. A DNT or Sec-GPC opt-out may instead yield 204 on analytics. Stop if any unexpected result occurs.

```sh
base=https://energydune-apex.tonygu0826.workers.dev
for path in enquiries analytics; do
  curl --silent --show-error --include "$base/api/$path/health"
  curl --silent --show-error --include --request OPTIONS "$base/api/$path" \
    --header 'Origin: https://energydune.com' \
    --header 'Access-Control-Request-Method: POST' \
    --header 'Access-Control-Request-Headers: Content-Type'
  curl --silent --show-error --include --request POST "$base/api/$path" \
    --header 'Origin: https://energydune.com' \
    --header 'Content-Type: application/octet-stream' --data-binary ''
done
```

## Cutover and rollback

1. Confirm the target account and existing service names. Keep the existing services running. Verify the two bindings before touching zone routes.
2. The zone operator can assign one HTTPS route matching `https://energydune.com/api/*` after confirming that this namespace is dedicated to these endpoints. Every other path in this namespace returns 404. Do not route the entire website through this Worker. Ensure cache rules bypass these paths.
3. Check both apex health paths and preflights before switching the site's endpoints and CSP. Preserve media types, privacy flags and the enquiry retry UUID. A healthy response does not demonstrate delivered email or a successful production write.
4. Keep the gateway workers.dev hostname and preview URLs disabled. Run Wrangler from this directory only. Check that the single HTTPS route and both service bindings are present after any deployment. The original service hostnames remain available to old pages.
5. To roll back, restore the prior frontend endpoints and CSP first, verify the existing services, then remove the new zone route. Never replay possibly accepted submissions.
