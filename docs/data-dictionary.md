# Data dictionary

All identifiers are invented. Timestamps are ISO 8601 local IST seconds (timezone-naive for this controlled fixture; a production system should use UTC plus display timezone). All amounts use whole INR; no floating point currency. A cohort date/hour is the first visit; request is constrained to the same date/hour.

## Raw file: events.csv

| Field | Definition / type |
|---|---|
| event_id | Nonempty transport identifier; repeats accepted only with identical normalized payload |
| visitor_id | Nonempty fictional visitor ID; unique to month in generated data |
| booking_id | Nonempty for request through terminal/payment stages; empty for visit/register |
| event_type | visit, register, request, accept, reject, complete, cancel, late_cancel, capture, refund |
| event_ts | ISO local timestamp to seconds |
| cohort_date | ISO originating date (Oct/Nov 2026) |
| hour | Integer 0–23; first visit/request hour |
| language | English, Hindi, Telugu, Other |
| channel | Organic, Paid, Referral |
| amount_inr | Positive for capture/refund; zero for other stages |
| reason | Synthetic terminal/refund reason, otherwise empty |

State machine: exactly one visit; optional one register; optional one request after registration. Request has exactly one accept or reject. Accepted has exactly one terminal complete/cancel/late_cancel; late cancellation ≥12 hours after acceptance. Completed has one ₹50 capture; one or more refund transactions allowed after capture, cumulative credit ≤ captured amount. Reject has no completion/payment. All dimensions match the visitor. A transport retry does not create another business event.

## Raw file: capacity.csv

| Field | Definition |
|---|---|
| cohort_date | ISO cohort date |
| hour | 0–23 |
| language | supported languages |
| slots | Nonnegative integer synthetic bookable slots in that cell; must cover accepted bookings |

The combination is unique. Slots are shared across acquisition channels. The fixture uses accepted + unused slots, so cannot identify causal effects.

## Model tables

| Table | Grain / key | Important fields |
|---|---|---|
| dim_date | one cohort date | month (YYYY-MM), day_of_month |
| dim_hour | hour | formatted hour_label |
| dim_language | language | one of supported categories |
| dim_channel | channel | acquisition source |
| fact_visitor | visitor_id | dimensions, registered 0/1 |
| fact_booking | booking_id | visitor_id lineage, dimensions, request_ts/disposition_ts, outcome, accepted/completed/cancelled/late_cancelled flags, disposition_wait_sec, nullable accept_wait_sec |
| fact_payment | payment_event_id | booking_id lineage, dimensions, payment_ts, payment_type (capture/refund), positive amount_inr |
| fact_capacity | cohort_date/hour/language | slots |

Model relationships for BI: date/hour/language → all facts, channel → visitor/booking/payment only. Visitor_id and booking_id remain audit/lineage fields; do not connect facts in the BI model.

## Measure contracts

| Measure | Formula |
|---|---|
| Visitors | distinct visitor IDs |
| Registrations | sum of registered indicator |
| Requests | count unique booking IDs |
| Accepted / completed | sum respective flags |
| Unaccepted | requests − accepted |
| Accepted not completed | accepted − completed = cancel + late_cancel |
| Acceptance rate | accepted / requests; undefined if no requests |
| Completion given acceptance | completed / accepted; undefined if no acceptance |
| Average accepted wait | sum accepted wait seconds / accepted count / 60; null if none |
| Gross receipts | sum captures only; must equal completed × ₹50 |
| Refund credits | sum refund records, positive value |
| Net collections | gross − refunds; excludes expenses/taxes |
| Shared capacity | sum slots at date/hour/language grain; all-channel |
| Recovered requests (scenario) | sum by selected hour/language of min(unaccepted, slots × uplift × fill) |
| Extra completed (scenario) | recovered × observed accepted-to-completed rate |
| Extra gross (scenario) | extra completed × ₹50 |

Rates and waits recompute from summed numerators/denominators. Never average segment percentages to get the overall rate. Scenario is expected value (may be fractional); display rounds only at presentation. Financial amounts are booking-cohort collections, not accounting recognition.
