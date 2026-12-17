-- Apply after 0001. No customer fields or credentials in the scheduler state.
CREATE TABLE IF NOT EXISTS delivery_monitor (
  singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
  checked_at INTEGER NOT NULL,
  next_run_at INTEGER NOT NULL,
  last_error TEXT
);
-- Cascades on the same 90-day purge as its lead. D1 enforces foreign keys.
CREATE TABLE IF NOT EXISTS delivery_checks (
  request_id TEXT PRIMARY KEY NOT NULL REFERENCES leads(request_id) ON DELETE CASCADE,
  checked_at INTEGER NOT NULL,
  next_check_at INTEGER NOT NULL,
  checks INTEGER NOT NULL,
  last_error TEXT
);
CREATE INDEX IF NOT EXISTS leads_reconcile
  ON leads(updated_at) WHERE notification_status = 'accepted' AND delivery_status IN ('unknown', 'delayed');
