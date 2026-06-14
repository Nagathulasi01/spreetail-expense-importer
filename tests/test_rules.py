import pandas as pd

from src.anomaly_rules import detect_anomalies


def make_df(**overrides):
    row = {
        "date": "14-02-2026",
        "description": "Groceries",
        "paidby": "Aisha",
        "amount": "100",
        "currency": "INR",
        "splittype": "equal",
        "splitdetails": "",
        "notes": "",
    }
    row.update(overrides)
    return pd.DataFrame([row])


def has_anomaly(df, field):
    return any(anomaly[1] == field for anomaly in detect_anomalies(df))


def test_detects_date_issue():
    df = make_df(date="32-13-2026")

    assert has_anomaly(df, "date")


def test_detects_negative_amount():
    df = make_df(amount="-50")

    assert has_anomaly(df, "amount")


def test_detects_settlement_or_refund():
    df = make_df(description="Refund from dinner")

    assert has_anomaly(df, "business_rule")


def test_detects_equal_split_conflict():
    df = make_df(splittype="equal", splitdetails="Aisha 70%, Rohan 30%")

    assert has_anomaly(df, "splitdetails")


def test_detects_zero_amount():
    df = make_df(amount="0")

    assert has_anomaly(df, "amount")
