# Fictional data

- powerbi-demo-import.zip contains the eight dimensional/fact CSVs generated from the complete synthetic dataset (85,000 visitors, 10,500 bookings, 6,000 captures, 176 refund events, 5,856 capacity cells).
- sample-input/ is a tiny inspectable, six-visitor raw input with complete per-visitor histories, including refund, late cancellation, rejected, registered-only and visit-only examples. It supports the same validation command without overwriting the full report.
- Full raw events are generated deterministically using python -m src.pipeline. They are excluded from version control to keep the repository light. No data was taken from an employer, customer or payment service.
