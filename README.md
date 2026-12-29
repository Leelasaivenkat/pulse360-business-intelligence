# Pulse360 · Booking Intelligence

**Actual workflow video:** [Watch the captioned terminal walkthrough (MP4)](docs/project-walkthrough.mp4) — Actual synthetic data pipeline, SQLite analysis and dashboard logic tests (not browser capture). Recorded local interaction with synthetic data; no narration.

**Why can bookings and revenue fall while website traffic grows?**

Pulse360 is an end-to-end, reproducible business analytics case study. It traces an anonymized fictional booking platform from visit to completion, reconciles payment events to the correct cohort, diagnoses funnel leakage, and exposes a capacity sensitivity model. Designed to demonstrate analytical reconciliation, funnel diagnosis and reproducible decision support.

![Computed executive summary from the generated dataset; not a dashboard screenshot](reports/executive-summary.svg)

> **[Open the live interactive dashboard](https://leelasaivenkat.github.io/pulse360-business-intelligence/).** You can also download [index.html](index.html) and run it offline with no server, account, internet, SDK, API key or external JavaScript. The five pages use the same verified SQL aggregate cube.
>
> **[Download the native Power BI Project ZIP](powerbi/native-pulse360.zip).** This contains a genuine Microsoft PBIP/PBIR project, full embedded synthetic dataset, TMSL semantic model, five native pages, 65 DAX measures and 15 relationships. The Microsoft CLI returned zero errors/warnings for static report validation. Open, refresh and save PBIX using the free Windows Desktop application; see [instructions](powerbi/README.md). Native Desktop execution and visual rendering have not yet been verified.

## Business problem

Management notices that visitors grew 42.9%, but gross receipts declined 12.5%. Before adding staff, leaders need to know whether traffic converts into requests, whether requests are accepted, whether accepted bookings complete, and how refunds change net collections.

## Verified results

| Funnel / measure | October 2026 | November 2026 | Change |
|---|---:|---:|---:|
| Unique visitors | 35,000 | 50,000 | +42.9% |
| Registrations | 8,000 | 12,000 | +50.0% |
| Booking requests | 4,500 | 6,000 | +33.3% |
| Accepted bookings | 3,800 | 3,500 | −7.9% |
| Completed sessions | 3,200 | 2,800 | −12.5% |
| Request accepted | 84.4% | 58.3% | −26.1 pp |
| Accepted → completed | 84.2% | 80.0% | −4.2 pp |
| Average accepted wait | 5.44 min | 7.91 min | +45.5% |
| Gross receipts | ₹160,000 | ₹140,000 | −12.5% |
| Refund credits | ₹2,775 | ₹4,550 | +64.0% |
| Net collections | ₹157,225 | ₹135,450 | −13.9% |

**Diagnosis:** November lost 2,500 requests before acceptance and another 700 after acceptance (480 regular cancellations, 220 late cancellations). The largest conversion deterioration is acceptance, not customer acquisition. In the fictional 17:00–22:59 cohort, November Hindi acceptance is 123/969 = 12.7% and Telugu 89/793 = 11.2%; in October these are 75.9% and 78.5%. Accepted waits in those November segments reach 14.77 and 15.58 minutes. The synthetic generator deliberately introduces evening bottlenecks, so this is a controlled example, not a finding about an actual company or proof of a causal staffing effect.

**Recommendation:** investigate hourly availability, routing, abandonment and service quality; conduct a time-boxed capacity experiment in those language/hour cells before scaling. Monitor margin and refunds, not just gross. The default sensitivity model (+20% slots, 60% fill, observed 80% completion given acceptance) adds approximately 594 acceptances, 475 completions and ₹23,758 gross; this is a conditional scenario, not a forecast or business impact claim.

## What makes the implementation credible

- 139,776 transport event rows; 139,476 canonical events after removing exactly 300 identical retries. Conflicting duplicates fail validation.
- Relational model: 85,000 visitor facts, 10,500 booking facts, individual capture/refund transactions and 5,856 capacity cells.
- Effective cohort attribution: 21 late cancellations and 11 refunds happen after the original booking month boundary; they remain attributed to the originating cohort.
- Data-quality checks reject invalid dates, inconsistent dimensions, impossible funnel transitions, duplicate booking ownership, over-refunds and slots below accepted counts.
- SQL reconciles payment and funnel facts at separate grains. An independently implemented Python reducer matches all 576 month/hour/language/channel cells.
- 23 Python tests and 2,500 dashboard page/filter rendering combinations, plus simulated DOM event wiring. Actual live desktop browser testing also passed all five pages, Telugu 18:00 filter (20/128 accepted, 15.6%; 14.2-minute accepted wait), financial reconciliation, scenario 20% → ₹23,758 additional gross / 0% → ₹0, reset and downloaded CSV contents. See [test evidence](docs/acceptance.md).

## Demo in two minutes

1. **Executive:** show traffic +42.9%, gross −12.5%, acceptance −26.1 percentage points.
2. **Conversion:** trace 6,000 requests to 3,500 acceptances, 2,800 completed and precisely 700 later cancellations.
3. **Staffing:** filter to Telugu and 18:00, compare wait and acceptance; the shared staffing pool intentionally ignores acquisition channel.
4. **Financials:** show capture checks: 2,800 × ₹50 = ₹140,000 gross; subtract ₹4,550 refund credits to get ₹135,450 net collections.
5. **Scenario:** click Reset, set 20% capacity and 60% fill, then change the fill assumption. Explain why recovery is capped by unaccepted demand in each language/hour cell. Download CSV of selected KPIs.

See the architecture and acceptance criteria for implementation details.

## Quick start

Requirements: Python 3.10+ (standard library only); Node.js 18+ for optional JavaScript test. No packages to install. Validated with Python 3.12.16 and Node 24.24.0. Run in the repository root:

    python -m src.pipeline
    python -m unittest discover -s tests -v
    node tests/test_dashboard.mjs

The build writes synthetic inputs, an SQLite database, Power BI import CSVs, and validation artifacts under build/. It also regenerates the offline index.html and reports. Open index.html locally; use normal browser print/export if needed. Original fixture schema is described in [data dictionary](docs/data-dictionary.md).

To inspect the miniature six-visitor input and run the same pipeline against it without replacing the canonical demo:

    python -m src.pipeline --input data/sample-input --out build/sample

The raw input CSVs are generated, not committed in full. A complete 8-table import pack is provided in [data/powerbi-demo-import.zip](data/powerbi-demo-import.zip). To query the warehouse with the Python SQLite standard library:

    python -c "import sqlite3; c=sqlite3.connect('build/pulse360.sqlite'); print(c.execute('SELECT COUNT(*), SUM(accepted), SUM(completed) FROM fact_booking').fetchone())"

Expected output: (10500, 7300, 6000).

## Architecture

![Conformed dimension star schema](docs/model.svg)

| Layer | Technology | Purpose |
|---|---|---|
| Event simulation | Python, seeded RNG, CSV | Reproducible visits, registrations, requests, disposition, completion, captures and refunds |
| Validation / ETL | Python + SQLite | Record contract, idempotency, constraints, SQL transformations and independent reducer |
| Semantic model | 4 facts and 4 conformed dimensions | Preserve denominator and event grain; avoid payment fan-out |
| Reporting | HTML, CSS, vanilla JavaScript | Offline interactive five-page experience; filtered KPI CSV |
| Power BI handoff | CSV, Power Query M, DAX | Native report reconstruction and expected-parity checks |
| Tests | unittest and Node assert | Fixtures, boundaries, reconciliation, DOM-contract wiring |

Deep dive: [architecture](docs/architecture.md), [SQL KPI query](sql/kpis.sql), [Power BI source](powerbi/README.md), [testing and acceptance](docs/acceptance.md).

## Contribution and limitations

This is a new AI-assisted portfolio demonstration built to the owner's requested project specification, with synthetic records only. It must not be represented as previous employer work, a production application, independently authored historical experience, or real business metrics. The owner supplied the portfolio brief and priorities. Substantial implementation was AI-assisted; independently completed technical work has not yet been documented.

SQLite, portable HTML and the live desktop-browser dashboard are validated. A PostgreSQL deployment path is documented but not run. Native PBIP/PBIR project source has been generated and schema-validated; Windows Power BI Desktop is needed to open, refresh, check the visual pages and save a real PBIX. No PBIX binary is fabricated. Mobile visual checks and a screen recording remain to be completed. There is no real payment gateway, customer data, staffing roster, authentication, accounting advice or profitability/cost model.

Next steps: measure real demand against independently captured slot supply; model multi-request users and multi-touch cohorts; add timezone handling and event-time dashboards; implement a controlled capacity experiment; validate Power BI Desktop/PBIX and optional PostgreSQL deployment.
