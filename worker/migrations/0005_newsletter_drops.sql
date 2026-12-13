-- Dropped deals-inbox mail (Wave D, D-C1, owner 2026-12-13): one row per day,
-- sender domain and reason, so the promo check can name stores whose mail is
-- being lost (a new sending domain, a DMARC mismatch, an oversized mail).
-- Only the domain, a count and a short subject are kept, for 30 days. No
-- addresses, no bodies, no subscriber data.
CREATE TABLE newsletter_drops (
  day INTEGER NOT NULL,                   -- unix day (seconds / 86400)
  from_domain TEXT NOT NULL,              -- From header domain, lowercased ("" when unread)
  reason TEXT NOT NULL,                   -- unknown_sender | not_authenticated | too_big
  count INTEGER NOT NULL DEFAULT 1,
  last_subject TEXT NOT NULL DEFAULT '',  -- at most 80 printable characters
  last_at INTEGER NOT NULL,
  PRIMARY KEY (day, from_domain, reason)
);
