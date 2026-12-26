# Two-minute walkthrough & interview preparation

## Demonstration script

**0:00–0:20 | Executive.** “This is a fictional two-month marketplace cohort. Traffic grew from 35,000 to 50,000. Gross receipts fell from ₹160,000 to ₹140,000. Requests themselves rose from 4,500 to 6,000, so lack of demand is not the main observed issue. Acceptance declined 26.1 percentage points.”

**0:20–0:45 | Conversion.** “November's 6,000 distinct requests are reconciled to 2,500 rejected/unaccepted, 480 regular cancellations, 220 late cancellations and 2,800 completions. Acceptance dropped much more than accepted-to-completed conversion. This fixes a common denominator error.”

**0:45–1:05 | Staffing.** Filter Telugu. Compare 17:00–22:59 hourly heatmap and wait; then choose a single hour. “The fixture intentionally creates an evening bottleneck. More evidence is needed before inferring a real capacity effect. Channel filters change demand, never the shared slot pool.”

**1:05–1:20 | Finance.** “Every completion has a ₹50 capture. November gross equals 2,800 × ₹50. Refunds are a separate transaction type; subtract ₹4,550 to get ₹135,450 net collections. Neither is operating profit.”

**1:20–2:00 | Scenario.** Reset filters, use default 20% capacity / 60% fill. “The model assumes additional fill and caps recovery by unaccepted demand at the language/hour grain. Existing acceptance-completion rate is 80%. Extra gross is roughly ₹23,758, conditional on the assumptions and excluding costs/refunds.” Change fill to 30%, show output change and export filtered KPI CSV.

## Inspect one record

After running the generator, query the database (Python standard library):

    python -c "import sqlite3; c=sqlite3.connect('build/pulse360.sqlite'); b=c.execute('SELECT booking_id FROM fact_payment WHERE payment_type=\'refund\' ORDER BY booking_id LIMIT 1').fetchone()[0]; print(c.execute('SELECT * FROM fact_booking WHERE booking_id=?',(b,)).fetchone()); print(*c.execute('SELECT payment_event_id,payment_ts,payment_type,amount_inr FROM fact_payment WHERE booking_id=? ORDER BY payment_ts',(b,)),sep='\n')"

Follow the same booking ID in both fact tables: one completed booking, one capture and one refund. A naive booking/payment join would yield two rows and overcount bookings.

## Technical interview prompts

- **Why event IDs rather than booking IDs for dedupe?** Multiple legitimate events belong to one booking; an exact transport retry repeats the event identifier. A changed event body under an identical ID is quarantined/rejected, not silently replaced.
- **Why a star schema and separate facts?** Booking facts and transaction facts have different grains. Joining captures/refunds to booking rows multiplies bookings; grouping each measure at conformed dimensions avoids fan-out.
- **Why not calculate rates with an average of rates?** Segment sizes differ; use sum accepted divided by sum requests. Similarly, mean wait uses total accepted wait seconds divided by accepted bookings.
- **How do you handle a refund on December 2 for a November visit?** Preserve both the money-event timestamp and originating November cohort date. Cohort finance and cash calendar are distinct views.
- **Why is shared capacity not sliced by channel?** Staffing pool is not allocated to Organic/Paid/Referral in the model; a channel-specific utilization or recovery calculation would falsely reuse capacity.
- **What does scenario output mean?** Expected value under explicit assumptions. It is not causal, not profit, and not guaranteed outcomes. Cap recovery by observed unaccepted demand and hold completion rate and price constant.
- **What would you do next?** Obtain independent slot availability and actual routing reason codes, quantify incremental staffing costs, run controlled experiment, test native Power BI model, and assess effects on service quality and refunds.
- **What did AI do?** AI assisted implementation, synthetic data, code/docs/tests. The project is a new portfolio case, not a claimed former employer deployment. Demonstrate your own learning by running the pipeline, explaining a chosen validation rule and changing one parameter or query.

## Learning checklist for the owner

1. Run the pipeline and inspect generated CSV and SQLite schema; explain the stage state machine.
2. Execute SQL CTEs in sql/kpis.sql; compare one aggregate row with manual event counts.
3. Add a duplicate event to the miniature fixture, rerun; amend the duplicate (same ID, changed value), confirm rejection.
4. Open HTML, use filters and scenario; explain the three important denominators.
5. Extract the native Power BI ZIP on Windows, open its PBIP, refresh and compare DAX outputs with the supplied golden CSV before saving a real PBIX. Rebuild an import/query or visual yourself to demonstrate learning.
6. Make a small documented enhancement yourself (additional cohort comparison or independently observed capacity measure), retest, record your contribution in Git history accurately.
