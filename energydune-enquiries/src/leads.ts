import type { Enquiry } from './validation.ts';

// The intake path uses a small subset of the D1 binding. No account API token
// or general purpose database client is required.
export interface LeadStore {
  prepare(sql: string): {
    bind(...values: (string | number | null)[]): {
      first<T>(): Promise<T | null>;
      run(): Promise<{ meta: { changes: number } }>;
    };
  };
}
type Claim = { state: 'claimed'; attempt: number } | { state: 'accepted' | 'conflict' | 'busy' | 'offline' };
export type Notification = { status: 'accepted'; messageId: string }
  | { status: 'failed' | 'uncertain' | 'conflict'; error: string };

const RETENTION_SECONDS = 90 * 86400;
const LEASE_SECONDS = 60;
// Stop manual retries before Resend's 24h idempotency window can lapse.
// A stale lease or a provider timeout can mean the original mail was accepted.
const RETRY_SECONDS = 23 * 3600;

// Bound both D1 waits so a database outage cannot consume the browser timeout.
// A late SQL statement may still commit. The predicates below fence stale writes.
async function withDeadline<T>(operation: Promise<T>): Promise<T> {
  let timer: ReturnType<typeof setTimeout> | undefined;
  const deadline = new Promise<never>((_, reject) => {
    timer = setTimeout(() => reject(new Error('storage_timeout')), 1500);
  });
  try { return await Promise.race([operation, deadline]); }
  finally { clearTimeout(timer); }
}

function storageWarning(stage: 'claim' | 'result' | 'cleanup') {
  // Never log D1 exceptions, bound parameters, provider IDs or request IDs.
  console.warn('enquiry_storage_failure', { stage });
}

export async function claimLead(db: LeadStore, enquiry: Enquiry, canSend: boolean): Promise<Claim> {
  // validateEnquiry always constructs the normalized fields in a fixed order.
  const payload = JSON.stringify(enquiry);
  try {
    const claim = await withDeadline(db.prepare(`
      INSERT INTO leads (request_id, enquiry_json, notification_status, attempts, last_error)
      VALUES (?, ?, ?, ?, ?)
      ON CONFLICT(request_id) DO UPDATE SET
        updated_at = unixepoch(), notification_status = 'sending', attempts = leads.attempts + 1
      WHERE leads.enquiry_json = excluded.enquiry_json
        AND excluded.notification_status = 'sending'
        AND (leads.attempts = 0 OR leads.created_at > unixepoch() - ?)
        AND (leads.notification_status IN ('failed', 'uncertain')
          OR (leads.notification_status = 'sending' AND leads.updated_at <= unixepoch() - ?))
      RETURNING attempts`).bind(
        enquiry.requestId, payload, canSend ? 'sending' : 'failed', canSend ? 1 : 0,
        canSend ? null : 'mail_unconfigured', RETRY_SECONDS, LEASE_SECONDS
      ).first<{ attempts: number }>());
    if (claim) return { state: 'claimed', attempt: claim.attempts };
  } catch {
    storageWarning('claim');
    return { state: 'offline' };
  }
  // An explicit refusal to claim is conclusive. Never fall back to a second
  // send if reading the reason fails after an existing record blocked the write.
  try {
    const row = await withDeadline(db.prepare(`
      SELECT enquiry_json = ? AS matches, notification_status,
        attempts > 0 AND created_at <= unixepoch() - ? AS expired
      FROM leads WHERE request_id = ?`).bind(payload, RETRY_SECONDS, enquiry.requestId)
      .first<{ matches: number; notification_status: string; expired: number }>());
    if (!row) return { state: 'busy' };
    if (!row.matches || row.notification_status === 'conflict') return { state: 'conflict' };
    if (row.notification_status === 'accepted') return { state: 'accepted' };
    return { state: row.expired ? 'conflict' : 'busy' };
  } catch {
    storageWarning('claim');
    return { state: 'busy' };
  }
}

export async function recordNotification(
  db: LeadStore, enquiry: Enquiry, attempt: number | null, result: Notification
): Promise<void> {
  const accepted = result.status === 'accepted';
  try {
    // If the initial write failed, give a recovered database one chance to
    // capture the lead. A fallback must never replace an accepted row or
    // attach a different payload's result to an existing request ID.
    const write = db.prepare(`
      INSERT INTO leads
        (request_id, enquiry_json, attempts, notification_status, provider_message_id, last_error)
      VALUES (?, ?, ?, ?, ?, ?)
      ON CONFLICT(request_id) DO UPDATE SET
        updated_at = unixepoch(), notification_status = excluded.notification_status,
        provider_message_id = excluded.provider_message_id, last_error = excluded.last_error
      WHERE leads.enquiry_json = excluded.enquiry_json AND leads.notification_status <> 'accepted'
        AND (excluded.notification_status = 'accepted'
          OR (leads.notification_status = 'sending' AND leads.attempts = ?))`)
      .bind(enquiry.requestId, JSON.stringify(enquiry), attempt ?? 1, result.status,
        accepted ? result.messageId : null, accepted ? null : result.error, attempt);
    const { meta } = await withDeadline(write.run());
    if (!meta.changes) storageWarning('result');
  } catch { storageWarning('result'); }
}

// Only the scheduled handler may perform cleanup. Never send or resend mail here.
export async function purgeExpiredLeads(db: LeadStore | undefined): Promise<void> {
  try {
    if (!db) throw new Error('missing_binding');
    await db.prepare('DELETE FROM leads WHERE created_at <= unixepoch() - ?').bind(RETENTION_SECONDS).run();
  } catch {
    storageWarning('cleanup');
    throw new Error('Enquiry retention cleanup failed');
  }
}
