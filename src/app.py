from pathlib import Path
import sys
import csv
import io

from flask import Flask, Response, render_template, request, jsonify
from sqlalchemy import desc

if __package__ in (None, ""):
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from src.config import UPLOAD_DIR, ALLOWED_EXTENSIONS
    from src.database import init_db, SessionLocal, ImportJob, Expense, Anomaly
    from src.importer import load_csv, build_report, build_anomaly_table
    from src.anomaly_rules import detect_anomalies
else:
    from .config import UPLOAD_DIR, ALLOWED_EXTENSIONS
    from .database import init_db, SessionLocal, ImportJob, Expense, Anomaly
    from .importer import load_csv, build_report, build_anomaly_table
    from .anomaly_rules import detect_anomalies

app = Flask(__name__, template_folder="../templates", static_folder="../static")

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
init_db()

def allowed_file(name):
    return "." in name and name.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def parse_amount(value):
    try:
        return float(str(value).replace(",", "").strip() or 0)
    except (TypeError, ValueError):
        return 0

def save_import_to_db(filename, df, anomalies):
    session = SessionLocal()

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
        expense = Expense(
            import_id=job.id,
            expense_date=str(row.get("date", "")),
            description=str(row.get("description", "")),
            paid_by=str(row.get("paidby", "")),
            amount=parse_amount(row.get("amount", "0")),
            currency=str(row.get("currency", "")),
            split_type=str(row.get("splittype", "")),
            notes=str(row.get("notes", "")),
            status="flagged" if idx in flagged_rows else "clean"
        )
        session.add(expense)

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
        "latest_imports": latest_imports,
    }

    session.close()
    return data

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html", **get_dashboard_data())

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
