import csv
import os
from datetime import datetime


def export_to_csv(data: dict, label: str, master: bool = False):
    os.makedirs("output", exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if master:
        work_logs_path = "output/master_work_logs.csv"
        asset_events_path = "output/master_asset_events.csv"
    else:
        work_logs_path = f"output/{label}_work_logs_{timestamp}.csv"
        asset_events_path = f"output/{label}_asset_events_{timestamp}.csv"

    work_logs = data.get("work_logs", [])
    if work_logs:
        with open(work_logs_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=work_logs[0].keys())
            writer.writeheader()
            writer.writerows(work_logs)

        print(f"Work logs saved: {work_logs_path}")

    asset_events = data.get("asset_events", [])
    if asset_events:
        with open(asset_events_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=asset_events[0].keys())
            writer.writeheader()
            writer.writerows(asset_events)

        print(f"Asset events saved: {asset_events_path}")