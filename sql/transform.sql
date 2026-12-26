INSERT INTO fact_visitor
SELECT visitor_id,cohort_date,hour,language,channel,
       MAX(event_type='register') AS registered
FROM stg_event GROUP BY visitor_id;
WITH rollup AS (
  SELECT booking_id,visitor_id,cohort_date,hour,language,channel,
      MIN(CASE WHEN event_type='request' THEN event_ts END) request_ts,
      MIN(CASE WHEN event_type IN ('accept','reject') THEN event_ts END) disposition_ts,
      MAX(event_type='accept') accepted,
      MAX(event_type='complete') completed,
      MAX(event_type='cancel') cancelled,
      MAX(event_type='late_cancel') late_cancelled,
      MAX(CASE WHEN event_type IN ('complete','cancel','late_cancel','reject') THEN event_type END) outcome
  FROM stg_event WHERE booking_id IS NOT NULL GROUP BY booking_id
), timed AS (
  SELECT *,CAST(ROUND((julianday(disposition_ts)-julianday(request_ts))*86400) AS INTEGER) waited FROM rollup
)
INSERT INTO fact_booking
SELECT booking_id,visitor_id,cohort_date,hour,language,channel,request_ts,disposition_ts,
  outcome,accepted,completed,cancelled,late_cancelled,waited,
  CASE WHEN accepted=1 THEN waited ELSE NULL END
FROM timed;
INSERT INTO fact_payment
SELECT event_id,booking_id,cohort_date,hour,language,channel,event_ts,event_type,amount_inr
FROM stg_event WHERE event_type IN ('capture','refund');
