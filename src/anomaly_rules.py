import pandas as pd
from collections import Counter

EXPECTED_COLS = [
    "date", "description", "paidby", "amount", "currency",
    "splittype", "splitwith", "splitdetails", "notes"
]

def normalize_columns(df):
    df = df.copy()
    df.columns = [
        c.strip().lower().replace(" ", "").replace("_", "")
        for c in df.columns
    ]
    return df

def is_ambiguous_date(value):
    parts = str(value).strip().replace("/", "-").split("-")

    if len(parts) < 3:
        return False

    try:
        first = int(parts[0])
        second = int(parts[1])
    except ValueError:
        return False

    return first <= 12 and second <= 12 and first != second

def dominant_currency(df):
    currencies = [
        str(value).strip().upper()
        for value in df.get("currency", [])
        if str(value).strip()
    ]

    if not currencies:
        return ""

    return Counter(currencies).most_common(1)[0][0]

def detect_anomalies(df):
    anomalies = []
    seen = set()
    main_currency = dominant_currency(df)

    for idx, row in df.iterrows():
        key = tuple(
            str(row.get(c, "")).strip().lower()
            for c in ["date", "description", "paidby", "amount", "currency"]
        )

        if key in seen:
            anomalies.append((idx, "duplicate", "medium", "Possible duplicate row", "flagged"))
        else:
            seen.add(key)

        date_val = str(row.get("date", "")).strip()
        parsed = pd.to_datetime(date_val, dayfirst=True, errors="coerce")

        if pd.isna(parsed):
            anomalies.append((idx, "date", "high", f"Invalid or ambiguous date: {date_val}", "needs_review"))
        elif is_ambiguous_date(date_val):
            anomalies.append((idx, "date", "medium", f"Ambiguous date format: {date_val}", "needs_review"))

        amt = row.get("amount", "")

        try:
            amt = float(str(amt).replace(",", "").strip())

            if amt < 0:
                anomalies.append((idx, "amount", "medium", "Negative amount may be refund or correction", "flagged"))

            if amt == 0:
                anomalies.append((idx, "amount", "medium", "Zero amount should be reviewed", "flagged"))

        except (TypeError, ValueError):
            anomalies.append((idx, "amount", "high", f"Unparseable amount: {row.get('amount', '')}", "needs_review"))

        st = str(row.get("splittype", "")).strip().lower()
        sd = str(row.get("splitdetails", "")).strip().lower()
        valid_split_types = {"", "equal", "custom", "percentage", "percent", "amount", "unequal"}

        if st not in valid_split_types:
            anomalies.append((idx, "splittype", "medium", f"Unknown split type: {st}", "needs_review"))

        if st and st != "equal" and not sd:
            anomalies.append((idx, "splitdetails", "high", f"Split type {st} requires split details", "needs_review"))

        custom_detail_words = ["custom", "percent", "%", "unequal", "share", "amount"]
        if st == "equal" and sd and (any(ch.isdigit() for ch in sd) or any(word in sd for word in custom_detail_words)):
            anomalies.append((idx, "splitdetails", "medium", "Equal split conflicts with numeric/custom split details", "flagged"))

        notes = str(row.get("notes", "")).lower()
        desc = str(row.get("description", "")).lower()

        if any(k in notes or k in desc for k in ["settlement", "paid back", "reimburs", "refund"]):
            anomalies.append((idx, "business_rule", "medium", "Row appears to be settlement/reimbursement rather than expense", "flagged"))

        currency = str(row.get("currency", "")).strip().upper()
        if main_currency and currency and currency != main_currency:
            anomalies.append((idx, "currency", "medium", f"Currency {currency} differs from dominant currency {main_currency}", "flagged"))

    return anomalies
