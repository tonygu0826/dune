import type { LeadStore } from './leads.ts';
import { PROVIDER_URL, readProviderResponse, type ProviderFetch } from './provider.ts';

const MAX_PER_RUN = 10;
const DAY = 86400;
const HOUR = 3600;
const MESSAGE_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
type Candidate = { request_id: string; provider_message_id: string; checks: number };
type Result = {
  status?: 'delivered' | 'bounced' | 'complained' | 'delayed';
  error?: 'invalid_id' | 'missing_key' | 'unauthorized' | 'access_denied' | 'rate_limited'
    | 'http_error' | 'network_error' | 'invalid_response' | 'failed' | 'suppressed' | 'canceled';
  pause?: number;
};

// Only scheduled jobs call this function. The URL is fixed apart from the
// validated UUID previously issued by the provider. Reject every redirect.
async function lookup(id: string, key: string, fetcher: ProviderFetch): Promise<Result> {
  if (!MESSAGE_ID.test(id)) return { error: 'invalid_id' };
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 4000);
  try {
    const response = await fetcher(PROVIDER_URL + '/' + id, {
      method: 'GET', headers: { Authorization: 'Bearer ' + key }, redirect: 'manual',
      cache: 'no-store', signal: controller.signal,
    });
    if (!response.ok) {
      await response.body?.cancel().catch(() => {});
      if (response.status === 401) return { error: 'unauthorized', pause: DAY };
      if (response.status === 403) return { error: 'access_denied', pause: DAY };
      if (response.status === 429) return { error: 'rate_limited', pause: HOUR };
      return { error: 'http_error', pause: HOUR };
    }
    // A successful GET can include the full email. Only the matching ID and
    // the allowlisted event are used. Bodies never enter storage or logs.
    const { data } = await readProviderResponse(response, 64 * 1024);
    const receipt = data as { id?: unknown; last_event?: unknown } | undefined;
    if (receipt?.id !== id) return { error: 'invalid_response', pause: HOUR };
    switch (receipt.last_event) {
      case 'delivered': case 'bounced': case 'complained': return { status: receipt.last_event };
      case 'delivery_delayed': return { status: 'delayed' };
      case 'failed': case 'suppressed': case 'canceled': return { error: receipt.last_event };
      case 'sent': case 'scheduled': case 'queued': case 'opened': case 'clicked': return {};
      default: return { error: 'invalid_response' };
    }
  } catch {
    return { error: 'network_error', pause: HOUR };
  } finally { clearTimeout(timer); }
}

async function pauseMonitor(db: LeadStore, seconds: number, error: Result['error']) {
  await db.prepare(`UPDATE delivery_monitor SET next_run_at = unixepoch() + ?, last_error = ?
    WHERE singleton = 1`).bind(seconds, error ?? null).run();
  console.warn('enquiry_delivery_check_paused', { reason: error });
}

export async function checkDelivery(db: LeadStore, key?: string, fetcher: ProviderFetch = fetch): Promise<void> {
  try {
    // A single claim serializes overlapping triggers and honors global cooldowns.
    const claim = await db.prepare(`
      INSERT INTO delivery_monitor (singleton, checked_at, next_run_at)
      VALUES (1, unixepoch(), unixepoch() + ?)
      ON CONFLICT(singleton) DO UPDATE SET checked_at = excluded.checked_at,
        next_run_at = excluded.next_run_at, last_error = NULL
      WHERE delivery_monitor.next_run_at <= unixepoch()
      RETURNING singleton`).bind(55 * 60).first();
    if (!claim) return;
    if (!key?.trim()) return await pauseMonitor(db, DAY, 'missing_key');
    for (let i = 0; i < MAX_PER_RUN; i++) {
      const row = await db.prepare(`
        SELECT l.request_id, l.provider_message_id, coalesce(c.checks, 0) AS checks
        FROM leads l LEFT JOIN delivery_checks c USING (request_id)
        WHERE l.notification_status = 'accepted' AND l.delivery_status IN ('unknown', 'delayed')
          AND l.updated_at >= unixepoch() - ?
          AND (c.next_check_at IS NULL OR c.next_check_at <= unixepoch())
        ORDER BY l.updated_at LIMIT 1`).bind(3 * DAY).first<Candidate>();
      if (!row) break;
      if (i > 0) await new Promise(resolve => setTimeout(resolve, 1000));
      const result = await lookup(row.provider_message_id, key, fetcher);
      if (result.pause) await pauseMonitor(db, result.pause, result.error);
      const finalError = ['invalid_id', 'failed', 'suppressed', 'canceled'].includes(result.error ?? '');
      const delay = result.pause ?? (finalError ? 4 * DAY : row.checks === 0 ? HOUR : row.checks === 1 ? 6 * HOUR : DAY);
      await db.prepare(`
        INSERT INTO delivery_checks (request_id, checked_at, next_check_at, checks, last_error)
        VALUES (?, unixepoch(), unixepoch() + ?, 1, ?)
        ON CONFLICT(request_id) DO UPDATE SET checked_at = excluded.checked_at,
          next_check_at = excluded.next_check_at, checks = delivery_checks.checks + 1,
          last_error = excluded.last_error`).bind(row.request_id, delay, result.error ?? null).run();
      if (result.status) {
        await db.prepare(`UPDATE leads SET delivery_status = ?
          WHERE request_id = ? AND provider_message_id = ?
            AND notification_status = 'accepted' AND delivery_status IN ('unknown', 'delayed')`)
          .bind(result.status, row.request_id, row.provider_message_id).run();
      }
      if (result.pause) break;
    }
  } catch {
    console.warn('enquiry_storage_failure', { stage: 'delivery' });
    throw new Error('Enquiry delivery check failed');
  }
}
