from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_RIGHT

from rate_lookup import MARKET_DISCOUNT


YELLOW = colors.HexColor("#FFD700")
RED = colors.HexColor("#CC0000")
DARK_BLUE = colors.HexColor("#00008B")
LIGHT_GRAY = colors.HexColor("#F5F5F5")


def safe_float(value):
    try:
        if value in ("", None):
            return None
        return float(value)
    except (ValueError, TypeError):
        return None


def build_line_items(rows: list) -> tuple:
    rental_rows = []
    service_rows = []
    rental_total = 0.0
    service_total = 0.0

    for row in rows:
        # Hide non-billable events like staged/inventory_only from invoice
        if row.get("billing_reason", "").startswith("non-billable action"):
            continue

        action = row.get("action", "")
        asset_type = row.get("asset_type", "")
        asset_serial = row.get("asset_serial", "")
        asset_label = row.get("asset_label", "")
        quantity = row.get("quantity", "1")
        rate = row.get("rate", "")
        billable_days = row.get("billable_days", "")
        billable_amount = row.get("billable_amount", "")
        start_date = row.get("start_date", "")
        stop_date = row.get("stop_date", "")

        label = asset_label or asset_type
        if asset_serial:
            label = f"{label} #{asset_serial}"

        rate_value = safe_float(rate)
        amount = safe_float(billable_amount)

        rate_str = f"${rate_value:,.2f}" if rate_value is not None else "—"
        amount_str = f"${amount:,.2f}" if amount is not None else "—"

        if action == "serviced":
            service_amount = amount if amount is not None else rate_value

            if service_amount is not None:
                service_total += service_amount
                amount_str = f"${service_amount:,.2f}"

            service_rows.append([
                start_date,
                f"Gen service - {label}",
                "",
                rate_str,
                str(quantity),
                amount_str,
            ])
        else:
            if amount is not None:
                rental_total += amount

            rental_rows.append([
                start_date,
                f"Rent - {label}",
                stop_date or "Active",
                rate_str,
                str(billable_days) if billable_days else "Active",
                amount_str,
            ])

    return rental_rows, service_rows, round(rental_total, 2), round(service_total, 2)


def generate_billing_report(asset_events: list, site_name: str, output_path: str):
    styles = getSampleStyleSheet()

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=0.5 * inch,
        leftMargin=0.5 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )

    story = []

    story.append(Paragraph(
        f"<b>Site: {site_name}</b>",
        ParagraphStyle("SiteHeader", fontSize=13, spaceAfter=6),
    ))

    dates = [r.get("start_date") for r in asset_events if r.get("start_date")]
    if dates:
        story.append(Paragraph(f"Start Date: {min(dates)}", styles["Normal"]))

    story.append(Spacer(1, 8))

    rental_rows, service_rows, rental_total, service_total = build_line_items(asset_events)

    discount = round(rental_total * MARKET_DISCOUNT, 2)
    site_total = round(rental_total - discount + service_total, 2)

    header = [["Start", "Description", "Stop", "$/Unit", "Rental Days", "Total"]]
    rental_label = [["", "Rental Equipment", "", "", "", ""]]
    all_rows = header + rental_label + rental_rows

    all_rows.append([
        "",
        "** MARKET DISCOUNT, -5% equipment rentals **",
        "",
        f"-{MARKET_DISCOUNT * 100:.0f}%",
        "",
        f"-${discount:,.2f}",
    ])

    if service_rows:
        all_rows += service_rows

    table = Table(
        all_rows,
        colWidths=[
            0.9 * inch,
            3.2 * inch,
            0.9 * inch,
            0.8 * inch,
            0.8 * inch,
            0.8 * inch,
        ],
    )

    discount_row_index = 2 + len(rental_rows)

    style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), DARK_BLUE),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),

        ("BACKGROUND", (0, 1), (-1, 1), YELLOW),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
        ("ALIGN", (1, 1), (1, 1), "CENTER"),

        ("FONTSIZE", (0, 2), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 2), (-1, -1), [colors.white, LIGHT_GRAY]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("ALIGN", (3, 2), (-1, -1), "RIGHT"),

        ("TEXTCOLOR", (0, discount_row_index), (-1, discount_row_index), RED),
        ("FONTNAME", (0, discount_row_index), (-1, discount_row_index), "Helvetica-Bold"),
    ])

    table.setStyle(style)
    story.append(table)

    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"<b>Estimated Total: ${site_total:,.2f}</b>",
        ParagraphStyle("SiteTotal", fontSize=10, alignment=TA_RIGHT),
    ))

    doc.build(story)
    print(f"Report saved: {output_path}")