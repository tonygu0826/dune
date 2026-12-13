# Lead storage and delivery checks

## Rollout

The Worker requires its existing origin, sender, rate limiter and sending secret. Use the existing Resend secret for receipt checks. Keep its current scope. A sending-only token may reject reads.

1. Provision a dedicated private D1 database for this Worker. Restrict account-level access to authorized operations staff. Confirm the data location and website privacy notice before storing enquiries. Keep test, preview and production databases separate.
2. Add a D1 binding named `LEADS` and an hourly scheduled trigger to the deployment configuration. The fragment below shows the new fields. Preserve existing settings, bindings and secrets and merge with any existing trigger list. Never publish placeholders.
3. Apply [0001_leads.sql](migrations/0001_leads.sql) then [0002_delivery_checks.sql](migrations/0002_delivery_checks.sql) to the target database. With the project version of Wrangler, use `npx wrangler d1 migrations apply LEADS --local` in the test environment first. After verifying the target database, the production equivalent uses `--remote`. A D1 administrator can also apply the two SQL files in order through the dashboard. Use one migration method consistently.
4. Run `npm run typecheck`, `npm test`, and `npm run build` on the configured release. The tests use SQLite and mock the mail provider. Deploy the reviewed bundle through the existing Worker release process. Verify the deployed binding, active Cron and the existing rate limiter. Check the privacy notice and ensure the application bundle contains no credentials.
5. Confirm `GET /health` reports the expected Worker version and mail configuration. Verify the private monitor after the first trigger. A public health check does not exercise SQL or prove that notifications reached a mail server. Review scheduled-handler errors and alert on stale monitor timestamps, storage warnings or failed notifications.

```toml
[[d1_databases]]
binding = "LEADS"
database_name = "<dedicated database name>"
database_id = "<database UUID>"

[triggers]
crons = ["17 * * * *"]
```

No public read, export, resend, lookup or cleanup route exists. Only an account administrator with appropriate database access can query stored enquiries. Avoid putting lead fields in logs, tickets, screenshots or analytics. A missing binding preserves the earlier email-only behavior. Check the binding explicitly after every release.

## Submission and retries

Only validated, rate-limited requests are stored. The row contains the normalized form, UUID, UTC Unix timestamps, notification outcome, attempt count, last classified error, provider message ID and separate delivery state. No browser headers, IP addresses, honeypot values, access tokens or raw provider responses are stored in D1.

* A new request claims one row before contacting the provider. Missing email settings leave a valid lead in `failed` with zero attempts. A missing or unavailable rate limiter fails closed before collection.
* A matching accepted replay returns the previous acceptance without sending again. Reusing the UUID with changed content yields 409. A concurrent submission gets 503 while a 60-second lease is active. The visitor can retry an unchanged request. There is no scheduled resend.
* A provider rejection leaves the original row in `failed` or `conflict`. A network error, timeout or malformed success leaves it in `uncertain`. Consult the provider before any manual resend. The original idempotency key is reused. For previously attempted notifications the Worker stops retries after 23 hours from creation to stay within the provider's 24-hour deduplication window.
* A D1 operation on the submission path has a 1.5-second deadline. If the first write fails, the Worker logs a fixed stage, keeps the original email path available and attempts to persist the outcome. If D1 remains unavailable the lead may exist only at the mail provider or mailbox. A failed result write can leave a stale `sending` row. Cross-request deduplication during a database outage relies on the provider's finite idempotency window. Do not promise exactly-once delivery during outages or after expiry.

## Hourly job

Each run removes leads at least 90 days old, including their associated check records. Retries and receipt checks do not extend the retention period. Backups, mailbox copies and provider storage follow separate policies. If scheduling stops, restore it and verify deletion. A rollback to an email-only build also requires a separate approved cleanup process for existing D1 records.

For up to ten accepted, unconfirmed notifications from the last 72 hours, the job checks the stored provider UUID with `GET /emails/{id}`. Requests are sequential, at least one second apart, with a four-second abort timer. Redirects are rejected. The body is bounded and the returned ID must match. The job never sends mail. Further checks back off for one hour, six hours and then 24 hours. A check may age out with an unknown result.

| Private status | Meaning |
| --- | --- |
| `notification_status = accepted` | The provider issued a message ID. |
| `delivery_status = unknown` | No verified delivery event. Sent or queued events leave this unchanged. |
| `delayed`, `bounced`, `complained`, `delivered` | Last explicit provider event recorded by this checker. Delivered means recipient mail server acceptance. Inbox placement and reading remain unverified. Polling stops after the first delivered, bounced or complained result. |
| `delivery_monitor.last_error = unauthorized` or `access_denied` | HTTP 401 or 403. Read permission may be missing. The job pauses provider reads for 24 hours. Mail submission and retention continue. |
| `rate_limited`, `network_error`, `http_error` | The batch stops and reads pause for an hour. |
| `delivery_checks.last_error = failed`, `suppressed`, or `canceled` | Provider indicated this terminal outcome. The record remains unconfirmed. |

An authorized operator can use these aggregate checks in private D1. The monitor records scheduling activity. A blank error does not show whether any candidates existed.

```sql
SELECT datetime(checked_at,'unixepoch') AS started_utc,
       datetime(next_run_at,'unixepoch') AS next_eligible_utc, last_error
FROM delivery_monitor;

SELECT notification_status, delivery_status, last_error, count(*) AS total,
       sum(attempts > 1) AS retried
FROM leads WHERE created_at >= unixepoch() - 86400
GROUP BY notification_status, delivery_status, last_error;

SELECT last_error, count(*) AS total FROM delivery_checks
WHERE checked_at >= unixepoch() - 86400 GROUP BY last_error;

SELECT count(*) AS overdue FROM leads WHERE created_at <= unixepoch() - 90 * 86400;
```

The live table should have zero overdue records just after a successful cleanup. If a scheduled job fails, monitor the scheduled invocation result as well as these counts. Application warning labels are `enquiry_storage_failure`, `enquiry_provider_failure` and `enquiry_delivery_check_paused`. Persistent log availability depends on the deployment's observability settings.
