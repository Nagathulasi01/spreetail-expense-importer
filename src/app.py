from pathlib import Path
import sys
import csv
import io
from datetime import datetime

from flask import Flask, Response, redirect, render_template, request, jsonify, session, url_for
from sqlalchemy import desc

if __package__ in (None, ""):
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from src.config import UPLOAD_DIR, ALLOWED_EXTENSIONS
    from src.database import (
        init_db, SessionLocal, ImportJob, Expense, Anomaly, User, Group,
        Membership, Settlement, ExpenseSplit
    )
    from src.importer import load_csv, build_report, build_anomaly_table
    from src.anomaly_rules import detect_anomalies
else:
    from .config import UPLOAD_DIR, ALLOWED_EXTENSIONS
    from .database import (
        init_db, SessionLocal, ImportJob, Expense, Anomaly, User, Group,
        Membership, Settlement, ExpenseSplit
    )
    from .importer import load_csv, build_report, build_anomaly_table
    from .anomaly_rules import detect_anomalies

app = Flask(__name__, template_folder="../templates", static_folder="../static")
app.secret_key = "demo-expense-app-secret"

DEMO_USERS = ["Aisha", "Rohan", "Priya", "Meera", "Dev", "Sam"]
DEFAULT_GROUP_NAME = "Flatmates Shared Expenses"
DEFAULT_MEMBERSHIPS = {
    "Aisha": ("2026-02-01", "", "Flatmate"),
    "Rohan": ("2026-02-01", "", "Flatmate"),
    "Priya": ("2026-02-01", "", "Flatmate"),
    "Meera": ("2026-02-01", "2026-03-31", "Moved out after March"),
    "Sam": ("2026-04-15", "", "Joined later"),
    "Dev": ("", "", "Only included for trip/USD expenses"),
}

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
init_db()

def seed_demo_data():
    db = SessionLocal()

    for name in DEMO_USERS:
        if not db.query(User).filter(User.name == name).first():
            db.add(User(name=name))

    db.commit()

    group = db.query(Group).filter(Group.name == DEFAULT_GROUP_NAME).first()
    if not group:
        group = Group(name=DEFAULT_GROUP_NAME)
        db.add(group)
        db.commit()

    for name, (active_from, active_to, note) in DEFAULT_MEMBERSHIPS.items():
        user = db.query(User).filter(User.name == name).first()
        exists = db.query(Membership).filter(
            Membership.user_id == user.id,
            Membership.group_id == group.id
        ).first()

        if not exists:
            db.add(Membership(
                user_id=user.id,
                group_id=group.id,
                active_from=active_from,
                active_to=active_to,
                note=note,
            ))

    db.commit()
    db.close()

seed_demo_data()

def allowed_file(name):
    return "." in name and name.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def parse_amount(value):
    try:
        return float(str(value).replace(",", "").strip() or 0)
    except (TypeError, ValueError):
        return 0

def current_user_name():
    return session.get("user_name")

def get_default_group(db):
    return db.query(Group).filter(Group.name == DEFAULT_GROUP_NAME).first()

def find_user(db, name):
    return db.query(User).filter(User.name == str(name).strip()).first()

def parse_date(value):
    try:
        return datetime.strptime(str(value).strip(), "%d-%m-%Y")
    except ValueError:
        try:
            return datetime.strptime(str(value).strip(), "%Y-%m-%d")
        except ValueError:
            return None

def is_member_active(membership, expense_date):
    if not membership.active_from and not membership.active_to:
        return False

    if not expense_date:
        return True

    active_from = parse_date(membership.active_from) if membership.active_from else None
    active_to = parse_date(membership.active_to) if membership.active_to else None

    if active_from and expense_date < active_from:
        return False

    if active_to and expense_date > active_to:
        return False

    return True

def members_for_expense(db, group, expense_date, currency, description):
    memberships = db.query(Membership).filter(Membership.group_id == group.id).all()
    members = []
    is_trip_or_usd = str(currency).upper() == "USD" or "trip" in str(description).lower()

    for membership in memberships:
        if membership.user.name == "Dev":
            if is_trip_or_usd:
                members.append(membership.user)
            continue

        if is_member_active(membership, expense_date):
            members.append(membership.user)

    return members

def parse_custom_splits(db, split_details):
    splits = []

    for part in str(split_details or "").replace(",", ";").split(";"):
        text = part.strip()
        if not text:
            continue

        tokens = text.replace(":", " ").split()
        if len(tokens) < 2:
            continue

        user = find_user(db, tokens[0])
        amount = parse_amount(tokens[-1].replace("%", ""))

        if user and amount > 0:
            splits.append((user, amount))

    return splits

def create_expense_splits(db, expense, split_details=""):
    group = get_default_group(db)
    split_type = str(expense.split_type or "equal").strip().lower()
    expense_date = parse_date(expense.expense_date)

    if split_type in ["exact", "share", "custom", "amount", "unequal", "percentage", "percent"]:
        custom_splits = parse_custom_splits(db, split_details)
        if custom_splits:
            for user, amount in custom_splits:
                db.add(ExpenseSplit(expense_id=expense.id, user_id=user.id, amount=amount, note=split_type))
            return

    members = members_for_expense(db, group, expense_date, expense.currency, expense.description)
    if not members:
        payer = find_user(db, expense.paid_by)
        members = [payer] if payer else []

    if not members:
        return

    share = round((expense.amount or 0) / len(members), 2)
    for member in members:
        db.add(ExpenseSplit(expense_id=expense.id, user_id=member.id, amount=share, note="equal"))

def calculate_balances():
    db = SessionLocal()
    users = db.query(User).order_by(User.name).all()
    expenses = db.query(Expense).order_by(Expense.id).all()
    settlements = db.query(Settlement).order_by(Settlement.id).all()

    balances = {user.name: 0 for user in users}
    traces = {user.name: [] for user in users}

    for expense in expenses:
        payer = expense.paid_by_user or find_user(db, expense.paid_by)
        if payer:
            balances[payer.name] += expense.amount or 0
            traces[payer.name].append(f"Paid {expense.amount:.2f} for {expense.description}")

        if expense.splits:
            for split in expense.splits:
                balances[split.user.name] -= split.amount or 0
                traces[split.user.name].append(f"Owes {split.amount:.2f} for {expense.description}")
        else:
            group = get_default_group(db)
            members = members_for_expense(db, group, parse_date(expense.expense_date), expense.currency, expense.description)
            if members:
                share = round((expense.amount or 0) / len(members), 2)
                for member in members:
                    balances[member.name] -= share
                    traces[member.name].append(f"Owes {share:.2f} for {expense.description}")

    for payment in settlements:
        balances[payment.payer.name] += payment.amount or 0
        balances[payment.receiver.name] -= payment.amount or 0
        traces[payment.payer.name].append(f"Settlement paid {payment.amount:.2f} to {payment.receiver.name}")
        traces[payment.receiver.name].append(f"Settlement received {payment.amount:.2f} from {payment.payer.name}")

    creditors = [[name, amount] for name, amount in balances.items() if amount > 0.01]
    debtors = [[name, -amount] for name, amount in balances.items() if amount < -0.01]
    who_owes = []
    i = 0
    j = 0

    while i < len(debtors) and j < len(creditors):
        debtor_name, debt = debtors[i]
        creditor_name, credit = creditors[j]
        amount = round(min(debt, credit), 2)
        who_owes.append({"from": debtor_name, "to": creditor_name, "amount": amount})
        debtors[i][1] = round(debt - amount, 2)
        creditors[j][1] = round(credit - amount, 2)

        if debtors[i][1] <= 0.01:
            i += 1
        if creditors[j][1] <= 0.01:
            j += 1

    result = {
        "balances": balances,
        "traces": traces,
        "who_owes": who_owes,
    }

    db.close()
    return result

def save_import_to_db(filename, df, anomalies):
    session = SessionLocal()
    group = get_default_group(session)

    flagged_rows = set(a[0] for a in anomalies)

    job = ImportJob(
        filename=filename,
        total_rows=len(df),
        clean_rows=len(df) - len(flagged_rows),
        flagged_rows=len(flagged_rows)
    )

    session.add(job)
    session.commit()

    for idx, row in df.iterrows():
        paid_by = str(row.get("paidby", "")).strip()
        paid_by_user = find_user(session, paid_by)
        expense = Expense(
            import_id=job.id,
            group_id=group.id if group else None,
            paid_by_user_id=paid_by_user.id if paid_by_user else None,
            expense_date=str(row.get("date", "")),
            description=str(row.get("description", "")),
            paid_by=paid_by,
            amount=parse_amount(row.get("amount", "0")),
            currency=str(row.get("currency", "")),
            split_type=str(row.get("splittype", "")),
            notes=str(row.get("notes", "")),
            status="flagged" if idx in flagged_rows else "clean"
        )
        session.add(expense)
        session.flush()
        create_expense_splits(session, expense, row.get("splitdetails", ""))

    for a in anomalies:
        anomaly = Anomaly(
            import_id=job.id,
            row_number=a[0] + 1,
            field_name=a[1],
            anomaly_type=a[1],
            severity=a[2],
            message=a[3],
            action_taken=a[4]
        )
        session.add(anomaly)

    session.commit()
    import_id = job.id
    session.close()

    return import_id

def get_dashboard_data():
    session = SessionLocal()

    total_imports = session.query(ImportJob).count()
    total_expenses = session.query(Expense).count()
    total_anomalies = session.query(Anomaly).count()
    total_settlements = session.query(Settlement).count()
    latest_imports = (
        session.query(ImportJob)
        .order_by(desc(ImportJob.uploaded_at))
        .limit(10)
        .all()
    )

    data = {
        "total_imports": total_imports,
        "total_expenses": total_expenses,
        "total_anomalies": total_anomalies,
        "total_settlements": total_settlements,
        "latest_imports": latest_imports,
    }

    session.close()
    return data

@app.route("/")
def home():
    return render_template("index.html", current_user=current_user_name())

@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name in DEMO_USERS:
            session["user_name"] = name
            return redirect(url_for("dashboard"))
        error = "Please choose one of the demo users."

    return render_template("login.html", users=DEMO_USERS, error=error, current_user=current_user_name())

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html", **get_dashboard_data(), current_user=current_user_name())

@app.route("/groups")
def groups():
    db = SessionLocal()
    group = get_default_group(db)
    memberships = (
        db.query(Membership)
        .filter(Membership.group_id == group.id)
        .order_by(Membership.id)
        .all()
    )
    member_rows = [
        {
            "name": membership.user.name,
            "active_from": membership.active_from or "-",
            "active_to": membership.active_to or "Present",
            "note": membership.note or "",
        }
        for membership in memberships
    ]
    data = {
        "group_name": group.name,
        "memberships": member_rows,
        "current_user": current_user_name(),
    }
    db.close()
    return render_template("groups.html", **data)

@app.route("/expenses", methods=["GET", "POST"])
def expenses():
    db = SessionLocal()
    group = get_default_group(db)
    users = db.query(User).order_by(User.name).all()
    error = ""

    if request.method == "POST":
        description = request.form.get("description", "").strip()
        paid_by = request.form.get("paid_by", "").strip()
        amount = parse_amount(request.form.get("amount", "0"))

        if not description or not paid_by or amount <= 0:
            error = "Description, paid by, and a positive amount are required."
        else:
            paid_by_user = find_user(db, paid_by)
            expense = Expense(
                group_id=group.id,
                paid_by_user_id=paid_by_user.id if paid_by_user else None,
                expense_date=request.form.get("expense_date", "").strip(),
                description=description,
                paid_by=paid_by,
                amount=amount,
                currency=request.form.get("currency", "INR").strip() or "INR",
                split_type=request.form.get("split_type", "equal").strip() or "equal",
                notes=request.form.get("notes", "").strip(),
                status="manual",
            )
            db.add(expense)
            db.flush()
            create_expense_splits(db, expense, request.form.get("split_details", ""))
            db.commit()
            db.close()
            return redirect(url_for("expenses"))

    expense_rows = [
        {
            "id": expense.id,
            "expense_date": expense.expense_date,
            "description": expense.description,
            "paid_by": expense.paid_by,
            "amount": expense.amount,
            "currency": expense.currency,
            "split_type": expense.split_type,
            "status": expense.status,
            "splits": ", ".join(f"{split.user.name}: {split.amount:.2f}" for split in expense.splits),
        }
        for expense in db.query(Expense).order_by(desc(Expense.id)).all()
    ]
    data = {
        "expenses": expense_rows,
        "users": users,
        "error": error,
        "current_user": current_user_name(),
    }
    db.close()
    return render_template("expenses.html", **data)

@app.route("/balances")
def balances():
    data = calculate_balances()
    return render_template("balances.html", **data, current_user=current_user_name())

@app.route("/settlements", methods=["GET", "POST"])
def settlements():
    db = SessionLocal()
    group = get_default_group(db)
    users = db.query(User).order_by(User.name).all()
    error = ""

    if request.method == "POST":
        payer = find_user(db, request.form.get("payer", ""))
        receiver = find_user(db, request.form.get("receiver", ""))
        amount = parse_amount(request.form.get("amount", "0"))

        if not payer or not receiver or payer.id == receiver.id or amount <= 0:
            error = "Choose two different members and enter a positive amount."
        else:
            db.add(Settlement(
                group_id=group.id,
                payer_user_id=payer.id,
                receiver_user_id=receiver.id,
                amount=amount,
                currency=request.form.get("currency", "INR").strip() or "INR",
                notes=request.form.get("notes", "").strip(),
            ))
            db.commit()
            db.close()
            return redirect(url_for("settlements"))

    settlement_rows = [
        {
            "id": payment.id,
            "payer": payment.payer.name,
            "receiver": payment.receiver.name,
            "amount": payment.amount,
            "currency": payment.currency,
            "settled_at": payment.settled_at,
            "notes": payment.notes,
        }
        for payment in db.query(Settlement).order_by(desc(Settlement.id)).all()
    ]
    data = {
        "settlements": settlement_rows,
        "users": users,
        "error": error,
        "current_user": current_user_name(),
    }
    db.close()
    return render_template("settlements.html", **data)

@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("file")

    if not file or not allowed_file(file.filename):
        return jsonify({"error": "CSV file required"}), 400

    path = UPLOAD_DIR / file.filename
    file.save(path)

    df = load_csv(path)
    anomalies = detect_anomalies(df)
    report = build_report(df, anomalies)

    import_id = save_import_to_db(file.filename, df, anomalies)

    flagged_rows = len(set(a[0] for a in anomalies))

    return jsonify({
        "success": True,
        "import_id": import_id,
        "report": report,
        "rows": len(df),
        "clean_rows": len(df) - flagged_rows,
        "flagged_rows": flagged_rows,
        "anomalies": len(anomalies),
        "anomaly_table": build_anomaly_table(anomalies)
    })

@app.route("/export/<int:import_id>")
def export_import(import_id):
    export_format = request.args.get("format", "csv").lower()
    session = SessionLocal()

    job = session.get(ImportJob, import_id)
    if not job:
        session.close()
        return jsonify({"error": "Import not found"}), 404
    filename = job.filename

    anomalies = (
        session.query(Anomaly)
        .filter(Anomaly.import_id == import_id)
        .order_by(Anomaly.row_number)
        .all()
    )

    rows = [
        {
            "import_id": import_id,
            "row": anomaly.row_number,
            "field": anomaly.field_name,
            "severity": anomaly.severity,
            "message": anomaly.message,
            "action": anomaly.action_taken,
        }
        for anomaly in anomalies
    ]

    session.close()

    if export_format == "json":
        return jsonify({
            "import_id": import_id,
            "filename": filename,
            "anomalies": rows,
        })

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["import_id", "row", "field", "severity", "message", "action"])
    writer.writeheader()
    writer.writerows(rows)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=anomalies-import-{import_id}.csv"},
    )

if __name__ == "__main__":
    app.run(debug=True)
