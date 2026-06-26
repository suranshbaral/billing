import os
import uuid
from extractor import extract_from_note, extract_site_name_from_header
from exporter import export_to_csv
from validator import validate_work_logs, validate_asset_events
from billing import apply_billing
from report_generator import generate_billing_report

DEFAULT_SITE_BY_NOTE = {
    "notes1.txt": "MDS Daffy Pad",
    "notes2.txt": "MDS Daffy Pad",
}

def load_note(filepath: str) -> str:
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()

def process_note(note_file: str, run_id: str):
    filepath = os.path.join("sample_notes", note_file)
    print(f"\nProcessing: {note_file}")

    note_text = load_note(filepath)

    site_name = extract_site_name_from_header(note_text)
    if not site_name:
        site_name = DEFAULT_SITE_BY_NOTE.get(note_file, os.path.splitext(note_file)[0])

    result = extract_from_note(note_text)

    work_logs = result.get("work_logs", [])
    asset_events = result.get("asset_events", [])

    for row in work_logs:
        row["site_name"] = row.get("site_name") or site_name
        row["source_note"] = note_file
        row["run_id"] = run_id

    for row in asset_events:
        row["site_name"] = row.get("site_name") or site_name
        row["source_note"] = note_file
        row["run_id"] = run_id

    work_logs = validate_work_logs(work_logs)
    asset_events = validate_asset_events(asset_events)
    asset_events = apply_billing(asset_events)

    base = os.path.splitext(note_file)[0]

    export_to_csv(
        {"work_logs": work_logs, "asset_events": asset_events},
        base
    )

    pdf_path = f"output/{base}_invoice.pdf"
    generate_billing_report(asset_events, site_name, pdf_path)

    work_review = sum(1 for r in work_logs if r.get("needs_review"))
    asset_review = sum(1 for r in asset_events if r.get("needs_review"))

    print(f"  → {len(work_logs)} work logs, {len(asset_events)} asset events")
    print(f"  → Needs review: {work_review} work logs, {asset_review} asset events")
    print(f"  → Invoice: {pdf_path}")

def process_all_notes():
    notes_dir = "sample_notes"
    note_files = [f for f in os.listdir(notes_dir) if f.endswith(".txt")]

    if not note_files:
        print("No note files found in sample_notes/")
        return

    run_id = str(uuid.uuid4())[:8]

    for note_file in sorted(note_files):
        process_note(note_file, run_id)

    print(f"\nDone. Run ID: {run_id}")

if __name__ == "__main__":
    process_all_notes()