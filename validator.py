VALID_ASSET_ACTIONS = {
    "delivered", "picked_up", "staged", "installed", "rigged_up",
    "rigged_down", "serviced", "repaired", "swapped", "inventory_only",
    "attempted_work"
}

VALID_WORK_ACTION_TYPES = {
    "delivery", "pickup", "service", "install", "rig_up", "rig_down",
    "inspection", "troubleshooting", "inventory", "attempted_work",
    "staging", "swap", "repair", "other"
}

GROUP_ASSET_TYPES = {
    "wall lights", "wall light", "cords", "50a cords", "turtles",
    "gps turtles", "normal turtles", "y-turtle", "containment",
    "containments", "buckets", "grounding rods", "lugs", "acorns",
    "50 amp cords", "100' cords", "25' cords", "50' cords",
    "power cables", "wall light rack"
}


def merge_review_reason(existing: str, flags: list) -> str:
    parts = []

    if existing:
        for item in existing.split(","):
            item = item.strip()
            if item and item not in parts:
                parts.append(item)

    for flag in flags:
        if flag not in parts:
            parts.append(flag)

    return ", ".join(parts)


def validate_work_logs(work_logs: list) -> list:
    for row in work_logs:
        flags = []

        if not row.get("date"):
            flags.append("missing date")

        if not row.get("site_name"):
            flags.append("unknown site")

        if "," in str(row.get("tech_initials", "")):
            flags.append("multiple techs")

        labor = row.get("labor_hours")
        if labor is None or labor == "":
            flags.append("missing labor hours")

        action_type = row.get("action_type")
        if action_type not in VALID_WORK_ACTION_TYPES:
            flags.append(f"invalid action_type: {action_type}")

        if str(row.get("confidence", "")).lower() == "low":
            flags.append("low confidence")

        if flags:
            row["needs_review"] = True
            row["review_reason"] = merge_review_reason(
                row.get("review_reason", ""),
                flags
            )

    return work_logs


def validate_asset_events(asset_events: list) -> list:
    for row in asset_events:
        flags = []

        asset_type = str(row.get("asset_type", "")).lower().strip()
        action = row.get("action")

        if not row.get("date"):
            flags.append("missing date")

        if not row.get("site_name"):
            flags.append("unknown site")

        if action not in VALID_ASSET_ACTIONS:
            flags.append(f"invalid action: {action}")

        if not row.get("asset_serial") and asset_type not in GROUP_ASSET_TYPES:
            flags.append("missing serial")

        if str(row.get("confidence", "")).lower() == "low":
            flags.append("low confidence")

        if "," in str(row.get("related_tech", "")):
            flags.append("multiple techs")

        if flags:
            row["needs_review"] = True
            row["review_reason"] = merge_review_reason(
                row.get("review_reason", ""),
                flags
            )

    return asset_events