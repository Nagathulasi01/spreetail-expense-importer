import pandas as pd
from .anomaly_rules import normalize_columns

def load_csv(path):
    df = pd.read_csv(path)
    return normalize_columns(df)

def build_report(df, anomalies):
    lines = [f"Total rows: {len(df)}", f"Anomalies: {len(anomalies)}"]
    for a in anomalies:
        lines.append(f"Row {a[0] + 1}: {a[1]} | {a[2]} | {a[3]} | action={a[4]}")
    return "\n".join(lines)

def build_anomaly_table(anomalies):
    return [
        {
            "row": a[0] + 1,
            "field": a[1],
            "severity": a[2],
            "message": a[3],
            "action": a[4]
        }
        for a in anomalies
    ]