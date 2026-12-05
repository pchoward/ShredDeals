-- Searches that found nothing on the site (owner, 2026-12-05: "yes add the
-- zero-result search logging"). One row per day, sport, query and visitor;
-- the visitor is an HMAC of the IP and the day, so the same person can't be
-- followed across days, and the IP itself is never kept. Kept for
-- SEARCH_MISS_KEEP_SECONDS.
CREATE TABLE search_misses (
  day INTEGER NOT NULL,          -- unix day number
  sport TEXT NOT NULL,
  query TEXT NOT NULL,           -- normalized: lower case, single spaces, at most 60 characters
  visitor TEXT NOT NULL,
  PRIMARY KEY (day, sport, query, visitor)
);
CREATE INDEX search_misses_day ON search_misses (day);
