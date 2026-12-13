-- One aggregate counter per Toronto calendar day and allowlisted dimensions.
CREATE TABLE IF NOT EXISTS daily_counts (
  day TEXT NOT NULL,
  market TEXT NOT NULL CHECK (market IN ('CA', 'US', 'other')),
  lang TEXT NOT NULL CHECK (lang IN ('en', 'fr')),
  source TEXT NOT NULL CHECK (source IN ('direct', 'google', 'bing', 'ai', 'social', 'referral', 'internal')),
  page TEXT NOT NULL,
  product TEXT NOT NULL,
  event TEXT NOT NULL CHECK (event IN ('view','visitor','document','add','start','submit','accepted','failed')),
  count INTEGER NOT NULL DEFAULT 1 CHECK (count > 0),
  PRIMARY KEY (day, market, lang, source, page, product, event)
) WITHOUT ROWID;

-- Also prune when traffic resumes after a missed Cron run. The primary key starts with day.
CREATE TRIGGER IF NOT EXISTS prune_daily_counts
AFTER INSERT ON daily_counts
WHEN EXISTS (SELECT 1 FROM daily_counts WHERE day < date(NEW.day, '-89 days'))
BEGIN
  DELETE FROM daily_counts WHERE day < date(NEW.day, '-89 days');
END;
