# Decisions

## Flask

Flask was chosen because the assignment needs a small web app with a few routes. It is easy to read, beginner-friendly, and avoids unnecessary framework complexity.

## SQLite

SQLite was chosen because it works locally without a separate database server. It is a good fit for a small import-review assignment and keeps setup simple.

## SQLAlchemy

SQLAlchemy was used to define clear database models for import jobs, expenses, and anomalies. It keeps database code organized while still being readable.

## Rule-Based Anomaly Detection

The anomaly detection is intentionally rule-based instead of using machine learning. The required checks are clear business rules, so simple Python logic is easier to explain, test, and maintain.

## Export Routes

The export route supports CSV by default and JSON with `?format=json`. This keeps the API small while covering both spreadsheet and programmatic review needs.
