# Decisions

## MVP Upgrade

The project was upgraded from a CSV importer into a small shared expenses app with the minimum working features required by the assignment. Existing importer behavior was preserved.

## Flask

Flask remains a good fit because the app has simple pages and form submissions. It keeps the code beginner-friendly and easy to deploy on Render.

## SQLite

SQLite is used because it works locally and on a simple deployment without running a separate database service. This is enough for the assignment MVP.

## SQLAlchemy

SQLAlchemy is used for relational models: users, groups, memberships, expenses, expense splits, settlements, import jobs, and anomalies. A small compatibility helper adds missing columns to existing local SQLite databases.

## Demo Login

Login is intentionally session-based with hardcoded demo users. There are no passwords because the assignment asks for simple authentication, not production security.

## Rule-Based Anomaly Detection

Anomaly detection remains rule-based. The required checks are deterministic business rules, so machine learning would add complexity without improving the assignment.

## Balance Calculation

Balances are calculated from expenses, splits, and settlements:

- payer gets credited for the expense amount
- split members owe their share
- settlements adjust balances separately from expenses

The who-owes-whom output is a simple netting calculation.

## Limitations

- Custom split parsing is basic and expects simple text like `Aisha 100; Rohan 50`.
- There is only one seeded group.
- Existing CSV rows are not edited by hand.
- There is no production-grade authentication or database migration framework.
