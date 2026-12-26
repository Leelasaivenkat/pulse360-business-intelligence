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
