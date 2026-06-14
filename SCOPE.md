# Scope

## Included

- Simple session-based demo login.
- Hardcoded users: Aisha, Rohan, Priya, Meera, Dev, Sam.
- Default group: Flatmates Shared Expenses.
- Group member page with membership dates.
- Manual expense creation.
- Expense list.
- Equal split support.
- Basic exact/share/custom split parsing from simple split details.
- Relational SQLite tables for users, groups, memberships, expenses, splits, settlements, imports, and anomalies.
- Balance summary by person.
- Who-owes-whom settlement suggestions.
- Individual balance trace explaining which expenses and settlements contributed to each balance.
- Settlement recording between two members.
- Existing CSV upload, anomaly detection, dashboard, SQLite saving, and CSV/JSON export.
- Imported CSV expenses are stored and included in balances.
- Render-compatible start command: `gunicorn src.app:app`.

## Membership Rules

- Aisha, Rohan, Priya: active from 2026-02-01.
- Meera: active from 2026-02-01 to 2026-03-31.
- Sam: active from 2026-04-15.
- Dev: included only for trip/USD expenses.

## Anomaly Log

The app surfaces these anomaly types:

- duplicate rows
- invalid or ambiguous dates
- negative amounts
- zero amounts
- settlement/refund/reimbursement rows
- split type mismatch
- equal split with numeric/custom split details
- currency inconsistency against dominant currency

## Excluded

- Passwords and production authentication.
- Machine learning anomaly detection.
- Complex split editors.
- Multi-group creation UI.
- Editing or deleting expenses after creation.
- Real payment processing.
- Production database migrations.
- Advanced charts or analytics.
