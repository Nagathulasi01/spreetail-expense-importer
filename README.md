# Spreetail Expense Importer

A small Flask app for importing expense CSV files, detecting simple data issues, reviewing anomalies, and saving results to SQLite.

## Features

- Upload a CSV file from the browser.
- Normalize common column names.
- Detect rule-based anomalies:
  - duplicate rows
  - invalid or ambiguous dates
  - negative or zero amounts
  - settlement, refund, or reimbursement rows
  - split type mismatches
  - equal split conflicts with numeric/custom split details
  - currency values that differ from the dominant currency
- Save import jobs, expenses, and anomalies with SQLAlchemy.
- Show an import summary and anomaly review table.
- Dashboard with total imports, expenses, anomalies, and latest imports.
- Export anomaly reports as CSV or JSON.
- Pytest tests for key anomaly rules.

## Setup

```bash
python -m pip install -r requirements.txt
```

## Run

```bash
python -m src.app
```

Open the local Flask URL shown in the terminal, usually:

```text
http://127.0.0.1:5000
```

## Test

```bash
python -m pytest -q
```

## Export

After uploading a file, use the links shown on the results page:

- CSV: `/export/<import_id>`
- JSON: `/export/<import_id>?format=json`

## Project Structure

```text
src/
  app.py              Flask routes and database save flow
  anomaly_rules.py    Rule-based anomaly detection
  importer.py         CSV loading and report formatting
  database.py         SQLAlchemy models
  config.py           Paths and settings
templates/
  index.html          Upload and review UI
  dashboard.html      Import dashboard
tests/
  test_rules.py       Rule tests
.github/workflows/
  ci.yml              GitHub Actions test workflow
```
