from datetime import datetime

from rate_lookup import get_asset_rate, get_service_rate, MARKET_DISCOUNT
from validator import merge_review_reason


BILLABLE_ACTIONS = {
    "delivered", "installed", "rigged_up", "serviced", "swapped"
}

# Fixed report date for this billing run/demo.
# Later you can pass this from UI or CLI.
REPORT_DATE = "06/25/26"


def parse_date(date_str: str):
    if not date_str:
        return None

    date_str = str(date_str).strip()

    for fmt in ("%m/%d/%y", "%m/%d/%Y"):
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue

    return None


def calculate_rental_days(start_date: str, stop_date: str):
    start = parse_date(start_date)
    stop = parse_date(stop_date)

    if not start or not stop:
        return None

    delta = (stop - start).days
    return max(delta, 1)


def safe_int(value, default=1):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def calculate_billable_amount(row: dict) -> dict:
    action = row.get("action", "")
    asset_type = row.get("asset_type", "")
    service_type = row.get("service_type", "")
    quantity = safe_int(row.get("quantity"), 1)
    start_date = row.get("start_date", "")
    original_stop_date = row.get("stop_date", "")

    is_active = False
    calc_stop_date = original_stop_date

    if not calc_stop_date:
        calc_stop_date = REPORT_DATE
        is_active = True

    rate = None
    billable_days = None
    billable_amount = None
    discount_amount = None
    billing_reason = ""
    billing_flag = ""

    if action not in BILLABLE_ACTIONS:
        row["rate"] = None
        row["billable_days"] = None
        row["billable_amount"] = None
        row["discount_applied"] = None
        row["billing_reason"] = f"non-billable action: {action}"
        row["billing_flag"] = ""
        return row

    if action == "serviced" or service_type:
        service_rate = get_service_rate(service_type or action)

        if service_rate is not None:
            rate = service_rate
            billable_amount = service_rate * quantity
            billing_reason = f"flat service rate: {service_type or action}"
        else:
            billing_flag = f"unknown service rate: {service_type or action}"

    else:
        rate_info = get_asset_rate(asset_type)

        if not rate_info:
            billing_flag = f"no rate found for asset_type: {asset_type}"

        elif rate_info.get("rate") is None:
            billing_flag = f"rate unknown for: {asset_type}"

        else:
            rate = rate_info["rate"]
            billable_days = calculate_rental_days(start_date, calc_stop_date)

            if billable_days is not None:
                billable_amount = rate * quantity * billable_days
                billing_reason = f"{quantity} x ${rate}/day x {billable_days} days"

                if is_active:
                    billing_flag = "active deployment — billed through report date"
                    row["needs_review"] = True
            else:
                billing_flag = "active deployment — stop date pending pickup"

    # Important:
    # Do NOT apply discount here.
    # The report generator applies the market discount once at the site total level.
    if billable_amount is not None:
        billable_amount = round(billable_amount, 2)

    row["rate"] = rate
    row["billable_days"] = billable_days
    row["billable_amount"] = billable_amount
    row["discount_applied"] = discount_amount
    row["billing_reason"] = billing_reason
    row["billing_flag"] = billing_flag

    if billing_flag:
        row["needs_review"] = True
        row["review_reason"] = merge_review_reason(
            row.get("review_reason", ""),
            [billing_flag]
        )

    return row


def apply_billing(asset_events: list) -> list:
    return [calculate_billable_amount(row) for row in asset_events]