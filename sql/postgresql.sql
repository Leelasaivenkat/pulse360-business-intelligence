-- OPTIONAL PostgreSQL import path; not run against live PostgreSQL.
-- Generate data with python -m src.pipeline, then run psql -d <empty-db> -f sql/postgresql.sql from repo root.
-- This expects an empty database, never drops existing tables. Use a dedicated demo DB.
\set ON_ERROR_STOP on
BEGIN;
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

\copy dim_date FROM 'build/powerbi/dim_date.csv' CSV HEADER
\copy dim_hour FROM 'build/powerbi/dim_hour.csv' CSV HEADER
\copy dim_language FROM 'build/powerbi/dim_language.csv' CSV HEADER
\copy dim_channel FROM 'build/powerbi/dim_channel.csv' CSV HEADER
\copy fact_visitor FROM 'build/powerbi/fact_visitor.csv' CSV HEADER
\copy fact_booking FROM 'build/powerbi/fact_booking.csv' CSV HEADER
\copy fact_payment FROM 'build/powerbi/fact_payment.csv' CSV HEADER
\copy fact_capacity FROM 'build/powerbi/fact_capacity.csv' CSV HEADER
COMMIT;

-- Analytic examples after import:
-- Each fact is aggregated before joining. A direct visitor x booking x payment
-- join would multiply rows for refunded bookings and overstate counts.
WITH v AS (
 SELECT d.month,v.hour,v.language,v.channel,COUNT(*) visitors,SUM(registered) registrations
 FROM fact_visitor v JOIN dim_date d USING(cohort_date)
 GROUP BY 1,2,3,4
), b AS (
 SELECT d.month,b.hour,b.language,b.channel,COUNT(*) requests,SUM(accepted) accepted,
 SUM(completed) completed,SUM(cancelled) cancelled,SUM(late_cancelled) late_cancelled,
 COUNT(*)-SUM(accepted) unaccepted,COUNT(accept_wait_sec) wait_count,
 SUM(COALESCE(accept_wait_sec,0)) wait_sum_sec
 FROM fact_booking b JOIN dim_date d USING(cohort_date)
 GROUP BY 1,2,3,4
), p AS (
 SELECT d.month,p.hour,p.language,p.channel,
 SUM(CASE WHEN payment_type='capture' THEN amount_inr ELSE 0 END) gross,
 SUM(CASE WHEN payment_type='refund' THEN amount_inr ELSE 0 END) refunds
 FROM fact_payment p JOIN dim_date d USING(cohort_date) GROUP BY 1,2,3,4
)
SELECT v.month,v.hour,v.language,v.channel,visitors,registrations,
 COALESCE(requests,0) requests,COALESCE(accepted,0) accepted,COALESCE(completed,0) completed,
 COALESCE(cancelled,0) cancelled,COALESCE(late_cancelled,0) late_cancelled,
 COALESCE(unaccepted,0) unaccepted,COALESCE(wait_count,0) wait_count,
 COALESCE(wait_sum_sec,0) wait_sum_sec,COALESCE(gross,0) gross,COALESCE(refunds,0) refunds
FROM v LEFT JOIN b USING(month,hour,language,channel) LEFT JOIN p USING(month,hour,language,channel)
ORDER BY v.month,v.hour,v.language,v.channel;
