from datetime import datetime, timedelta
from io import BytesIO
from typing import List

from bson import ObjectId
from pytz import timezone
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.config import settings
from app.models.task_model import tasks_collection, summaries_collection
from app.schemas.task_schema import WeeklySummaryOut
from app.utils.email_service import send_email


async def _get_week_range_for_summary() -> tuple[datetime, datetime]:
    """
    Summary for last 7 days (Sun–Sat), intended to be sent on Saturday morning.
    """
    tz = timezone(settings.TIMEZONE)
    now = datetime.now(tz)

    # Go back to previous Sunday
    weekday = now.weekday()  # Monday=0 ... Sunday=6
    delta_to_sunday = (weekday + 1) % 7
    start = tz.localize(datetime(now.year, now.month, now.day, 0, 0, 0)) - timedelta(days=delta_to_sunday)
    end = start + timedelta(days=7)

    return start, end


def _build_weekly_summary_pdf(
    start: datetime,
    end: datetime,
    completed_titles: List[str],
    incomplete_titles: List[str],
) -> bytes:
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    y = height - 72  # top margin

    c.setFont("Helvetica-Bold", 16)
    c.drawString(72, y, "Weekly Task Summary")
    y -= 24

    c.setFont("Helvetica", 11)
    c.drawString(72, y, f"Week: {start.date()} to {end.date()}")
    y -= 24

    c.setFont("Helvetica-Bold", 12)
    c.drawString(72, y, f"Completed tasks ({len(completed_titles)}):")
    y -= 18

    c.setFont("Helvetica", 11)
    if completed_titles:
        for title in completed_titles:
            if y < 72:
                c.showPage()
                y = height - 72
                c.setFont("Helvetica", 11)
            c.drawString(90, y, f"- {title}")
            y -= 16
    else:
        c.drawString(90, y, "- None")
        y -= 16

    y -= 8
    c.setFont("Helvetica-Bold", 12)
    c.drawString(72, y, f"Incomplete tasks ({len(incomplete_titles)}):")
    y -= 18

    c.setFont("Helvetica", 11)
    if incomplete_titles:
        for title in incomplete_titles:
            if y < 72:
                c.showPage()
                y = height - 72
                c.setFont("Helvetica", 11)
            c.drawString(90, y, f"- {title}")
            y -= 16
    else:
        c.drawString(90, y, "- None")

    c.showPage()
    c.save()

    buffer.seek(0)
    return buffer.read()


async def generate_and_send_weekly_summary() -> None:
    start, end = await _get_week_range_for_summary()
    query = {
        "created_at": {"$gte": start, "$lt": end}
    }

    cursor = tasks_collection.find(query)
    completed_titles: List[str] = []
    incomplete_titles: List[str] = []

    async for doc in cursor:
        if doc.get("status") == "completed":
            completed_titles.append(doc["title"])
        else:
            incomplete_titles.append(doc["title"])

    completed_count = len(completed_titles)
    incomplete_count = len(incomplete_titles)

    # Store summary in DB
    summary_doc = {
        "week_start": start,
        "week_end": end,
        "completed_count": completed_count,
        "incomplete_count": incomplete_count,
        "completed_titles": completed_titles,
        "incomplete_titles": incomplete_titles,
        "created_at": datetime.now(timezone(settings.TIMEZONE)),
    }

    result = await summaries_collection.insert_one(summary_doc)
    summary_doc["_id"] = result.inserted_id

    # Prepare email body
    subject = "Weekly Task Summary"
    body_lines = [
        f"Week: {start.date()} to {end.date()}",
        "",
        f"Completed tasks ({completed_count}):",
        *([f"- {t}" for t in completed_titles] or ["- None"]),
        "",
        f"Incomplete tasks ({incomplete_count}):",
        *([f"- {t}" for t in incomplete_titles] or ["- None"]),
        "",
        "A PDF copy of this summary is attached for your records.",
    ]
    body = "\n".join(body_lines)

    # Build PDF attachment
    pdf_bytes = _build_weekly_summary_pdf(start, end, completed_titles, incomplete_titles)
    filename = f"weekly-summary-{start.date()}-to-{end.date()}.pdf"

    send_email(
        subject,
        body,
        attachments=[(filename, pdf_bytes, "application/pdf")],
    )


async def list_summaries() -> List[WeeklySummaryOut]:
    cursor = summaries_collection.find({}).sort("week_start", -1)
    summaries: List[WeeklySummaryOut] = []
    async for doc in cursor:
        doc["id"] = str(doc["_id"])
        del doc["_id"]
        summaries.append(WeeklySummaryOut(**doc))
    return summaries


async def get_summary(summary_id: str) -> WeeklySummaryOut | None:
    doc = await summaries_collection.find_one({"_id": ObjectId(summary_id)})
    if not doc:
        return None
    doc["id"] = str(doc["_id"])
    del doc["_id"]
    return WeeklySummaryOut(**doc)
