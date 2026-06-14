# Spreetail Shared Expense Importer

A simple Flask MVP for shared expenses and CSV import review. The app supports demo login, a default flatmates group, manual expenses, settlements, balances, anomaly detection, dashboard totals, and CSV/JSON anomaly export.

## Setup

```bash
python -m pip install -r requirements.txt
```

## Run Locally

```bash
python -m src.app
```

Open:

```text
http://127.0.0.1:5000
```

## Render Deployment

The Render start command remains:

```bash
gunicorn src.app:app
```

The existing `Procfile` also uses:

```text
web: gunicorn src.app:app
```

## Demo Users

Login is intentionally simple and session-based. Use one of:

- Aisha
- Rohan
- Priya
- Meera
- Dev
- Sam

## Main Pages

- `/login` - choose a demo user
- `/logout` - clear the session
- `/groups` - view the default group and membership dates
- `/expenses` - add and list expenses
- `/balances` - view balances, who owes whom, and balance traces
- `/settlements` - record and list payments
- `/dashboard` - summary dashboard and import history
- `/` - CSV importer
- `/upload` - CSV upload endpoint
- `/export/<import_id>` - export anomaly report as CSV
- `/export/<import_id>?format=json` - export anomaly report as JSON

## CSV Import

The importer keeps the existing behavior:

- Upload a CSV file.
- Normalize columns.
- Detect anomalies.
- Store the import job.
- Store all expenses.
- Store anomaly rows.
- Show an anomaly review table.
- Export anomalies as CSV or JSON.

Imported expenses are also added to the shared-expense balance flow using the default group.

## Anomaly Rules

- Duplicate rows
- Invalid or ambiguous dates
- Negative amounts
- Zero amounts
- Settlement, refund, or reimbursement detection
- Split type mismatch
- Equal split with numeric/custom split details
- Currency inconsistency when one row differs from the dominant currency

## Project Structure

```text
src/
  app.py              Flask routes, forms, imports, balances
  anomaly_rules.py    Rule-based anomaly detection
  importer.py         CSV loading and report formatting
  database.py         SQLAlchemy models
  config.py           Paths and settings
templates/
  index.html          CSV import UI
  login.html          Demo login
  groups.html         Group membership page
  expenses.html       Manual expense page
  balances.html       Balance summary and trace
  settlements.html    Settlement page
  dashboard.html      Summary dashboard
tests/
  test_rules.py       Rule tests
```

## Tests

```bash
python -m pytest -q
```
