import json
import re

from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI()

SYSTEM_PROMPT = """
You are a field notes parser for an oilfield equipment rental and services company.

Your job is to extract two types of records from raw technician notes:

1. work_logs — one per technician visit
2. asset_events — one per asset/equipment action mentioned

Return ONLY valid JSON in this exact format, nothing else:

{
  "work_logs": [
    {
      "date": "",
      "tech_initials": "",
      "site_name": "",
      "arrival_time": "",
      "offsite_time": "",
      "labor_hours": null,
      "drive_time_hours": null,
      "load_unload_hours": null,
      "work_description": "",
      "action_type": "",
      "confidence": "high",
      "raw_note_reference": "",
      "needs_review": false,
      "review_reason": ""
    }
  ],
  "asset_events": [
    {
      "date": "",
      "site_name": "",
      "asset_type": "",
      "asset_serial": "",
      "asset_label": "",
      "action": "",
      "quantity": 1,
      "start_date": "",
      "stop_date": "",
      "fuel_level": "",
      "meter_start_hours": null,
      "meter_end_hours": null,
      "service_hours": null,
      "service_type": "",
      "related_tech": "",
      "confidence": "high",
      "raw_note_reference": "",
      "needs_review": false,
      "review_reason": ""
    }
  ]
}

Allowed asset action values:
delivered, picked_up, staged, installed, rigged_up, rigged_down, serviced, repaired, swapped, inventory_only, attempted_work

Allowed work_log action_type values:
delivery, pickup, service, install, rig_up, rig_down, inspection, troubleshooting, inventory, attempted_work, staging, swap, repair, other

Rules:
- If a field is unknown or not mentioned, use null for numbers and empty string for text.
- confidence must be exactly one of: "high", "medium", or "low".
- raw_note_reference must be a short direct quote under 15 words from the note that supports the record.
- Use decimal hours:
    30 minutes = 0.5
    45 minutes = 0.75
    10 minutes = 0.17
    25 minutes = 0.42
- Extract DT, drive time, or Dr. time as drive_time_hours.
- load_unload_hours should only be populated if the note explicitly mentions loading, load time, loadout, or unloading. Never infer it from labor hours.
- Do not merge multiple technicians into one work_log. Each technician note becomes its own work_log unless individual hours cannot be separated, in which case keep one work_log and set needs_review=true.
- If multiple assets are mentioned with different actions, create one asset_event per asset.
- For delivered, set, staged, or installed assets, start_date should usually equal the note date.
- For picked up, removed, or returned assets, stop_date should usually equal the note date.
- Flag needs_review as true if times are ambiguous, duplicate entries seem to describe the same job, asset action is unclear, labor vs load time is unclear, or key billing fields are missing.
- Do not ignore equipment lists. If a note lists multiple asset numbers like "ELTM - 331,409,329,350", create one asset_event per asset number using the same date, site, action, and related_tech.
- For bulk equipment with no serial (wall lights, cords, turtles, containments), create one asset_event per type with quantity filled in.
- If multiple techs are written like "AP and JG", keep tech_initials as "AP, JG" and set needs_review=true with review_reason "multiple techs, hours may need to be split per person" unless individual hours are clearly separated in the note.
- If individual entries do not mention a site name, infer the site_name from the note header, title, asset section, or repeated location context at the top of the note.
"""


def extract_from_note(note_text: str) -> dict:
    response = client.chat.completions.create(
        model="gpt-4o",
        temperature=0,
        max_tokens=8000,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Parse this field note:\n\n{note_text}"}
        ],
    )

    raw = response.choices[0].message.content.strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        return {
            "work_logs": [],
            "asset_events": [],
            "parse_error": str(e),
            "raw_response": raw,
        }


def extract_site_name_from_header(note_text: str) -> str:
    """
    Extract the site/pad name from the header of a field note.
    Looks only at the first few lines before technician entries begin.
    """

    lines = note_text.strip().splitlines()

    for line in lines[:30]:
        line = line.strip()

        if not line:
            continue

        # Skip dates
        if re.search(r"\d{1,2}/\d{1,2}/\d{2,4}", line):
            continue

        # Skip phone numbers
        if re.search(r"\(\d{3}\)\s*\d{3}-\d{4}", line):
            continue

        # Skip GPS coordinates
        if re.search(r"-?\d+\.\d+\s*,\s*-?\d+\.\d+", line):
            continue

        # Skip mileage / travel notes
        if re.search(r"miles|minutes|shop", line, re.IGNORECASE):
            continue

        # Skip safety / compliance / locate blocks
        if line.startswith("**"):
            continue

        if line.lower().startswith("if "):
            continue

        if re.search(
            r"coman|ground|locate|grounding|supervisor|deploy|install|allowed|within|marker|visible|outside|area|another pad|STOP|exactix|ticket|noncompliance|requested|complete pad|dcp",
            line,
            re.IGNORECASE,
        ):
            continue

        # Skip separator lines
        if re.fullmatch(r"[-_—–\s]+", line):
            continue

        # Skip asset section headers
        if re.search(r"^assets\s*:?$", line, re.IGNORECASE):
            continue

        # First remaining meaningful line is assumed to be the site
        if len(line) > 3:
            return line

    return ""