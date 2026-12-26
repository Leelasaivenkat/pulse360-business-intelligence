PRAGMA foreign_keys = ON;
CREATE TABLE dim_date (
  cohort_date TEXT PRIMARY KEY, month TEXT NOT NULL, day_of_month INTEGER NOT NULL
);
CREATE TABLE dim_hour (
  hour INTEGER PRIMARY KEY CHECK(hour BETWEEN 0 AND 23), hour_label TEXT NOT NULL
);
CREATE TABLE dim_language (language TEXT PRIMARY KEY);
CREATE TABLE dim_channel (channel TEXT PRIMARY KEY);
-- Staging is a normalized event with its transport id retained for idempotency.
CREATE TABLE stg_event (
  event_id TEXT PRIMARY KEY, visitor_id TEXT NOT NULL, booking_id TEXT,
  event_type TEXT NOT NULL, event_ts TEXT NOT NULL, cohort_date TEXT NOT NULL,
  hour INTEGER NOT NULL, language TEXT NOT NULL, channel TEXT NOT NULL,
  amount_inr INTEGER NOT NULL, reason TEXT NOT NULL
);
CREATE INDEX stg_visitor ON stg_event(visitor_id);
CREATE INDEX stg_booking ON stg_event(booking_id);
CREATE TABLE fact_visitor (
  visitor_id TEXT PRIMARY KEY, cohort_date TEXT REFERENCES dim_date(cohort_date),
  hour INTEGER REFERENCES dim_hour(hour), language TEXT REFERENCES dim_language(language),
  channel TEXT REFERENCES dim_channel(channel), registered INTEGER CHECK(registered IN (0,1))
);
CREATE TABLE fact_booking (
  booking_id TEXT PRIMARY KEY, visitor_id TEXT NOT NULL REFERENCES fact_visitor(visitor_id),
  cohort_date TEXT REFERENCES dim_date(cohort_date), hour INTEGER REFERENCES dim_hour(hour),
  language TEXT REFERENCES dim_language(language), channel TEXT REFERENCES dim_channel(channel),
  request_ts TEXT NOT NULL, disposition_ts TEXT NOT NULL, outcome TEXT NOT NULL
    CHECK(outcome IN ('complete','cancel','late_cancel','reject')),
  accepted INTEGER CHECK(accepted IN(0,1)), completed INTEGER CHECK(completed IN(0,1)),
  cancelled INTEGER CHECK(cancelled IN(0,1)), late_cancelled INTEGER CHECK(late_cancelled IN(0,1)),
  disposition_wait_sec INTEGER NOT NULL CHECK(disposition_wait_sec>=0),
  accept_wait_sec INTEGER CHECK(accept_wait_sec>=0),
  CHECK(completed<=accepted AND cancelled+late_cancelled+completed=accepted)
);
CREATE TABLE fact_payment (
  payment_event_id TEXT PRIMARY KEY, booking_id TEXT REFERENCES fact_booking(booking_id),
  cohort_date TEXT REFERENCES dim_date(cohort_date), hour INTEGER REFERENCES dim_hour(hour),
  language TEXT REFERENCES dim_language(language), channel TEXT REFERENCES dim_channel(channel),
  payment_ts TEXT NOT NULL, payment_type TEXT NOT NULL CHECK(payment_type IN('capture','refund')),
  amount_inr INTEGER NOT NULL CHECK(amount_inr>0)
);
CREATE TABLE fact_capacity (
  cohort_date TEXT REFERENCES dim_date(cohort_date), hour INTEGER REFERENCES dim_hour(hour),
  language TEXT REFERENCES dim_language(language), slots INTEGER CHECK(slots>=0),
  PRIMARY KEY(cohort_date,hour,language)
);
