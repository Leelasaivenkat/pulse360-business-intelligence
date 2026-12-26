# Architecture & design decisions

## Business requirements

A fictional marketplace wants reliable management reporting over two booking cohorts. Every shown numerator must have an explicit denominator; cancellations and refunds must not masquerade as completed sessions. A reviewer should be able to filter language/hour, distinguish demand from shared supply, trace a record and alter a scenario.

| Requirement | Implementation |
|---|---|
| Repeatable event generation | Seed 20261226; 85,000 individual visitors over Oct/Nov 2026; generator assigns each visitor one language/channel/hour, one visit, optional registration and at most one request |
| Exactly match stated scenario | Seeded stage cardinalities; chosen subsets preserve funnel monotonicity; each completed booking captures ₹50 |
| Safe event ingestion | Exact-ID duplicate replay accepted only if entire normalized payload is identical; conflicting IDs raise DataError; every event contract validated before SQL |
| Explicit event grain | One transport row per event ID; one visitor per cohort; one request/booking; one payment row per capture/refund; availability per date/hour/language |
| Late event attribution | ISO local timestamps in IST; downstream actions can cross month boundaries but carry the originating cohort date; first visit and request hour coincide by generator design |
| Financial reconciliation | Gross independent from refund credits; 100% completed-to-capture check; cumulative refunds cannot exceed capture |
| Distinct fact aggregations | Aggregate visitors, bookings and payments by common dimensions before joining; no raw fact-to-fact joins |
| Time slicing | Date/month, hour, language, channel conformed dimensions; channel does not filter shared slots |
| Scenario guardrail | Extra slots per language/hour; assumed filled fraction; recover no more than each cell's unaccepted count; aggregate observed completion rate; ₹50 gross each; no causal interpretation |

## Data path

1. **Generate.** src/model.py writes events.csv and capacity.csv. The fixture overweights evening visits in the current month and deliberately increases rejected Hindi/Telugu evening requests. Capacity is constructed from accepted bookings plus unused slots to permit the scenario demonstration. These choices generate a controlled synthetic example, not independent causal evidence.
2. **Validate / normalize.** src/pipeline.py parses ISO timestamp and date, checks type and amount, maps empty booking IDs to NULL, deduplicates by ID and exact payload, validates visitor/booking state machines and payment order.
3. **Warehouse.** sql/schema.sql creates conformed dimensions and normalized facts. sql/transform.sql collapses stages, computes accepted/disposition wait seconds with timestamp difference; foreign key and integrity checks run. Payment records remain one row per money movement.
4. **Aggregate.** sql/kpis.sql uses three CTEs at the same grain and left-joins the request and payment metrics to visitor cohorts. Independent Python calculations use event sets and timestamp differences, then compare every cell's counts/amounts exactly.
5. **Serve.** The browser file embeds the month × hour × language × channel cube and month × hour × language capacity cube. It sums additive measures and recomputes rates; it never averages ratios from aggregated cells. No browser network connection is needed.
6. **Power BI.** Export eight typed CSV facts/dimensions. The native PBIP package embeds those identical CSV bytes in compressed native M partitions, with 15 active single-direction relationships, helper/parameter tables and reusable DAX. The official PBIR validator and independent source checks pass. Desktop execution remains pending; SQL/Python totals are its acceptance oracle.

## Design trade-offs

- **SQLite instead of PostgreSQL.** Local deterministic tests, zero setup, safe demo. PostgreSQL is appropriate for multi-user storage and concurrent ingestion; requires server, migration of timestamp arithmetic and operational tests. A source bootstrap script is included; not validated against a live PostgreSQL instance.
- **One request/visitor.** Makes the PDF's cohort counts inspectable and deterministic. Real users can initiate multiple sessions, so production needs separate user/cohort/session/booking dimensions and explicit attribution.
- **Cohort timestamp instead of payment month.** Supports funnel conversion across delayed events, but a finance team may require a cash-event-date view alongside the booking cohort. Not GAAP/Ind AS accounting.
- **Shared staffing slots.** A listener can service either acquisition channel, so allocating the same slots across each channel would duplicate capacity. Scenario disables when filtering a single channel.
- **No guessed accept-rate correlation.** Capacity and accepted values are composed to illustrate a hypothetical bottleneck; do not claim a statistical causal relationship.
- **Live web HTML plus native Power BI source.** A useful runnable artifact on Mac/Linux; native report must be created and independently measured in Windows Power BI Desktop.
- **No secrets/security theater.** Static fictional data requires no identity provider. Real data would need consent/retention, authentication, authorization, audit, row-level BI security and privacy design. Do not load real records into this portfolio.

## Extending to production

Introduce independent slot inventory with interval/minute granularity, recurring identifiers and service timezone; a late-data watermark and an immutable event ledger; replay/versioned transformations; automated CI, dashboard access controls, observability and reconciliation alerts. Design a randomized or staggered experiment with a no-change control, pre-specified completion and service quality metrics, and incremental cost before making staffing decisions.
