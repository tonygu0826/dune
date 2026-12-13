-- Private D1 database, bound only to the enquiry Worker as LEADS.
-- All timestamps are UTC Unix seconds. The first submission fixes expiry.
CREATE TABLE IF NOT EXISTS leads (
  request_id TEXT PRIMARY KEY NOT NULL,
  enquiry_json TEXT NOT NULL CHECK (json_valid(enquiry_json)),
  created_at INTEGER NOT NULL DEFAULT (unixepoch()),
  updated_at INTEGER NOT NULL DEFAULT (unixepoch()),
  notification_status TEXT NOT NULL CHECK (notification_status IN
    ('sending', 'accepted', 'failed', 'uncertain', 'conflict')),
  attempts INTEGER NOT NULL CHECK (attempts >= 0),
  last_error TEXT,
  provider_message_id TEXT,
  delivery_status TEXT NOT NULL DEFAULT 'unknown' CHECK (delivery_status IN
    ('unknown', 'delivered', 'bounced', 'complained', 'delayed')),
  CHECK ((notification_status = 'accepted') = (provider_message_id IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS leads_created_at ON leads(created_at);
CREATE INDEX IF NOT EXISTS leads_provider_message_id ON leads(provider_message_id)
  WHERE provider_message_id IS NOT NULL;
