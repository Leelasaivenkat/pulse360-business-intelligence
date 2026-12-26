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
| Actual public live desktop browser | PASS: all 5 pages, Telugu 18:00 acceptance 20/128 = 15.6% / accepted wait 14.2 min; November gross ₹140,000, refunds ₹4,550, net ₹135,450; scenario 20% default +₹23,758 then 0% → ₹0; reset and downloaded CSV verified; desktop visuals inspected |
| Native PBIP/PBIR source static validation | PASS: Microsoft Power BI Report Authoring CLI 0.5.0, 0 errors and 0 warnings; semantic source, references and all 576 cells independently checked |
| Power BI native PBIX / DAX and M runtime | NOT EXECUTED: Windows Power BI Desktop not available; source package and query parity instructions provided |
| Live PostgreSQL integration | NOT EXECUTED: no database server in environment |
| Mobile viewport / screen recording / native Power BI screenshots | NOT EXECUTED. Desktop web visuals inspected on the live GitHub Pages site; no screenshot file or video is claimed. |

The included [validation JSON](../reports/validation.json), [Python test log](../reports/test-log.txt) and [dashboard test log](../reports/dashboard-test-log.txt) are the recorded outputs. The native PBIP/PBIR project and DAX source are supplied; SQL and independent Python verify intended measure semantics, not actual Desktop evaluation. The executive summary SVG is a computed static figure, **not a screenshot of the web or Power BI reports.**

### Deliberate negative tests

The small test fixture exercises explicit errors: invalid date, conflicting transport ID, late cancel under 12 h, rejected completion, missing registration, request outside cohort hour, refund before capture, amount over captured amount, missing booking ID, missing capacity cell, accepted overflow and duplicate capacity cell. They are expected failures of bad input; the tests pass only when the validator refuses the records.

### Re-run

    python -m src.pipeline
    python -m unittest discover -s tests -v
    node tests/test_dashboard.mjs

No independent user-acceptance sign-off has occurred. The desktop browser walkthrough and CSV export were verified live; the prospective reviewer should verify mobile rendering, native Desktop pages and independent use. The project is not a production deployment.
