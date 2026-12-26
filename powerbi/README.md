# Power BI Desktop handoff

**Native project ready for Windows verification:** [Download the complete native PBIP/PBIR project ZIP](native-pulse360.zip), extract the entire folder, open Pulse360.pbip in the latest free Power BI Desktop on Windows, click Home → Refresh, verify the five native pages and DAX parity queries, then File → Save as → PBIX. The entire synthetic dataset is embedded in native M partitions, with no filesystem path or credentials. Microsoft Power BI Report Authoring CLI 0.5.0 returned zero errors and zero warnings. Fourteen tables, 65 DAX measures, 15 active relationships and 66 visual definitions are included. Native Windows Desktop runtime / DAX execution have not been verified, and no PBIX binary is claimed; see [native validation summary](native-validation.json).

The following manual CSV and DAX handoff remains useful for learning, modifying or rebuilding the semantic model from scratch.

1. On Windows, extract [powerbi-demo-import.zip](../data/powerbi-demo-import.zip) or regenerate using **python -m src.pipeline** and locate build/powerbi/.
2. In Desktop: Get data → Transform data → Manage parameters → New text parameter **FolderPath** with trailing slash/backslash. Add eight blank queries using the matching blocks in [powerquery.m](powerquery.m). Confirm null accepted waits stay blank and integer currency precision. Close & apply.
3. In Model view, relate dimensions with **one-to-many, single direction (dimension → fact)**. Disable/inspect automatic relationships; never join facts in the semantic model.
   - dim_date[cohort_date], dim_hour[hour], dim_language[language], dim_channel[channel] → corresponding field on each of fact_visitor, fact_booking, fact_payment.
   - Date, hour, language only → fact_capacity. **No channel relationship**; capacity is shared across channels.
   - Mark dim_date as date table. Sort hour_label by hour, and month ascending. Do not use implicit sum on flags when defining rates.
4. Add each measure from [measures.dax](measures.dax) separately. Create the two disconnected what-if parameter tables. Format rates as percentage, waits as decimal minutes, receipts as INR.
5. Build five pages using the specification below. Sync language, hour, acquisition-channel slicers across pages, but label supply all-channel and disable channel-filtered scenario. For Scenario page add a single-select month default November; October comparison can use a separate visual.
6. Reconcile October and November against [monthly-kpis.csv](../reports/monthly-kpis.csv) before saving a native PBIX. Compare acceptance 84.444% / 58.333%, accepted-only average wait 5.435 / 7.906 minutes, gross ₹160,000 / ₹140,000, refunds ₹2,775 / ₹4,550, net ₹157,225 / ₹135,450. Capture Reconciliation and Outcome Reconciliation must equal zero in all tested filters. Verify blank ratio when a slice has no eligible denominator, not an invented zero.
7. Test filters, incremental slot/capacity sliders and late cancellation attribution against the offline demo. Save a genuine PBIX only after this step. Do not claim screenshots from Power BI until produced.

## Five-page design

| Page | Primary visuals | Decision |
|---|---|---|
| Executive | 4 KPI cards, two-month funnel, November outcome breakdown | Which funnel transition fell? |
| Conversion | Transition-rate matrix, requests by language, outcome decomposition | Acceptance or post-acceptance loss? |
| Staffing | acceptance heatmap by language/hour, accepted-wait line, requests/slot table | Which cells warrant a capacity experiment? |
| Finance | gross/refund/net bridge, channel receipts, capture integrity | Do cash records reconcile to completion? |
| Scenario | disconnected capacity/fill sliders, extra slots/recovered requests/incremental gross | What is the conditional incremental gross? |

Do not set bidirectional relationships: one booking can have multiple payment rows. Gross is receipts at ₹50/session, not profit, and refund timing is attributed to original cohort. Use the portable dashboard as a working example of the five pages.
