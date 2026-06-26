import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, request, jsonify, render_template, send_file
import uuid

from extractor import extract_from_note, extract_site_name_from_header
from validator import validate_work_logs, validate_asset_events
from billing import apply_billing
from report_generator import generate_billing_report

app = Flask(__name__)

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

DEFAULT_SITE_BY_NOTE = {}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/process", methods=["POST"])
def process():
    data = request.get_json()
    note_text = data.get("note_text", "").strip()
    site_name_override = data.get("site_name", "").strip()

    if not note_text:
        return jsonify({"error": "No note text provided"}), 400

    run_id = str(uuid.uuid4())[:8]

    # Extract
    site_name = site_name_override or extract_site_name_from_header(note_text) or "Unknown Site"
    result = extract_from_note(note_text)

    work_logs = result.get("work_logs", [])
    asset_events = result.get("asset_events", [])

    for row in work_logs:
        row["site_name"] = row.get("site_name") or site_name
        row["run_id"] = run_id

    for row in asset_events:
        row["site_name"] = row.get("site_name") or site_name
        row["run_id"] = run_id

    # Validate
    work_logs = validate_work_logs(work_logs)
    asset_events = validate_asset_events(asset_events)

    # Billing
    asset_events = apply_billing(asset_events)

    # Generate PDF
    pdf_filename = f"invoice_{run_id}.pdf"
    pdf_path = os.path.join(OUTPUT_DIR, pdf_filename)
    generate_billing_report(asset_events, site_name, pdf_path)

    # Summary
    work_review = sum(1 for r in work_logs if r.get("needs_review"))
    asset_review = sum(1 for r in asset_events if r.get("needs_review"))

    return jsonify({
        "run_id": run_id,
        "site_name": site_name,
        "work_logs": work_logs,
        "asset_events": asset_events,
        "pdf_filename": pdf_filename,
        "summary": {
            "work_logs": len(work_logs),
            "asset_events": len(asset_events),
            "needs_review": work_review + asset_review
        }
    })


@app.route("/download/<filename>")
def download(filename):
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        return "File not found", 404
    return send_file(path, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True, port=5050)