-- "Didn't work" reports on promo codes (owner, 2026-12-02: "we dont want to
-- keep sending bad codes and having me manually test them"). One row per
-- store, code and reporter. The reporter is an HMAC of the visitor's IP, never
-- the IP itself. Kept for PROMO_REPORT_KEEP_SECONDS.
CREATE TABLE promo_reports (
  store TEXT NOT NULL,
  code TEXT NOT NULL,
  reporter TEXT NOT NULL,
  reported_at INTEGER NOT NULL,
  PRIMARY KEY (store, code, reporter)
);
CREATE INDEX promo_reports_at ON promo_reports (reported_at);
