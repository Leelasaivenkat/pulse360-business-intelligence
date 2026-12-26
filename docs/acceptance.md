# Test evidence and acceptance

Verified on Python 3.12.16, SQLite (Python standard library), Node 24.24.0. A full build was run. No external data/network/API was needed.

| Acceptance criterion | Result |
|---|---|
| ≥100,000 synthetic transport events | PASS: 139,776 |
| Exact PDF funnel counts and unit revenue | PASS for both months |
| Exact duplicates idempotent | PASS: 300 transport retries removed |
| Conflicting duplicate event rejected | PASS |
| Invalid calendar date / unknown dimension / missing booking ID / empty source | PASS |
| Impossible funnel order/state rejected | PASS |
| Late cancellation threshold validated | PASS |
| Refund cannot precede or exceed capture | PASS |
| Accepted count cannot exceed supplied cell slots; missing or duplicate capacity rejected | PASS |
| Cohort preserved after late cancellation/refund | PASS: 21 late cancels and 11 refunds cross a month boundary |
| SQL vs independent Python cube | PASS: all 576 hour/language/channel/month cells |
| All browser page/filter combinations render valid HTML strings, no NaN/Infinity | PASS: 2,500 combinations in Node |
| DOM event wiring: navigation, language, slider, reset | PASS in a minimal simulated DOM contract, not actual browser pixels |
| Scenario recovered ≤ unaccepted, zero lift = zero recovery, monotonic capacity assumption | PASS |
| Power BI native PBIX and DAX execution | NOT EXECUTED: Windows Power BI Desktop not available |
| Live PostgreSQL integration | NOT EXECUTED: no database server in environment |
| Real browser rendering, visual viewport inspection, screenshot, video | NOT EXECUTED: usable local Chromium executable unavailable; cloud browser blocked local-file URL |

The included [validation JSON](../reports/validation.json), [Python test log](../reports/test-log.txt) and [dashboard test log](../reports/dashboard-test-log.txt) are the recorded outputs. DAX source in powerbi/ is supplied for Desktop implementation; SQL and independent Python verify its intended measure semantics, not actual Desktop evaluation. The executive summary SVG is a computed static figure, **not a screenshot of the web or Power BI reports.**

### Deliberate negative tests

The small test fixture exercises explicit errors: invalid date, conflicting transport ID, late cancel under 12 h, rejected completion, missing registration, request outside cohort hour, refund before capture, amount over captured amount, missing booking ID, missing capacity cell, accepted overflow and duplicate capacity cell. They are expected failures of bad input; the tests pass only when the validator refuses the records.

### Re-run

    python -m src.pipeline
    python -m unittest discover -s tests -v
    node tests/test_dashboard.mjs

No independent user-acceptance sign-off has occurred. The prospective reviewer should run the walkthrough, visually verify mobile/desktop layout and export, and sign off before treating it as a production-ready report.
