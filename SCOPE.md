# Scope

## Included

- CSV upload through a Flask web page.
- Simple rule-based anomaly detection.
- Import summaries with total, clean, flagged, and anomaly counts.
- Anomaly review table in the browser.
- SQLite persistence for import jobs, expenses, and anomalies.
- Dashboard showing totals and latest imports.
- CSV and JSON export for anomaly reports.
- Automated tests for important anomaly rules.
- GitHub Actions workflow to install dependencies and run tests.

## Excluded

- Machine learning anomaly detection.
- User accounts, authentication, or permissions.
- Editing expenses after upload.
- Advanced dashboards or charts.
- Background jobs or async processing.
- Support for file formats other than CSV.
- Production deployment configuration.
