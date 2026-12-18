from io import BytesIO
from datetime import datetime, time, timedelta, timezone
try:
    from zoneinfo import ZoneInfo
except ImportError:
    from backports.zoneinfo import ZoneInfo
from uuid import uuid5, NAMESPACE_URL
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate
from reportlab.platypus import Table, TableStyle, Paragraph, Spacer

from icalendar import Calendar, Event


DAYS = {
    "Monday": 0,
    "Tuesday": 1,
    "Wednesday": 2,
    "Thursday": 3,
    "Friday": 4,
    "Saturday": 5,
    "Sunday": 6
}


# Format time

def format_time(value):

    if isinstance(value, time):

        return value.strftime("%H:%M")

    return time.fromisoformat(str(value)).strftime("%H:%M")


# Export PDF

def export_pdf(sections, schedule_type):

    output = BytesIO()

    document = SimpleDocTemplate(
        output,
        pagesize=landscape(A4)
    )

    styles = getSampleStyleSheet()

    content = [
        Paragraph("CourseCompass", styles["Title"]),
        Paragraph(
            schedule_type.title() + " Schedule",
            styles["Heading2"]
        ),
        Spacer(1, 15)
    ]

    rows = [
        [
            "Course Code",
            "Section",
            "Day",
            "Start",
            "End",
            "Room",
            "Instructor"
        ]
    ]

    for section in sections:

        row = [
            section["course_code"],
            section["section_id"],
            section["day"],
            format_time(section["start_time"]),
            format_time(section["end_time"]),
            section["room"],
            section["instructor"]
        ]

        cells = []

        for value in row:

            cells.append(
                Paragraph(
                    escape(str(value)),
                    styles["Normal"]
                )
            )

        rows.append(cells)

    table = Table(
        rows,
        colWidths=[95, 65, 85, 65, 65, 90, 145],
        repeatRows=1
    )

    table.setStyle(TableStyle([

        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#243B53")),

        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),

        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),

        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),

        ("TOPPADDING", (0, 0), (-1, -1), 10)

    ]))

    content.append(table)

    document.build(content)

    output.seek(0)

    return output


# Export iCalendar

def export_ics(sections, start_date, end_date):

    if start_date > end_date:

        raise ValueError("Invalid semester dates.")

    calendar = Calendar()

    calendar.add("prodid", "-//CourseCompass//Schedule//EN")
    calendar.add("version", "2.0")

    cairo = ZoneInfo("Africa/Cairo")

    for section in sections:

        day = DAYS[section["day"]]

        current_date = start_date

        while current_date.weekday() != day:

            current_date += timedelta(days=1)

        start = time.fromisoformat(
            format_time(section["start_time"])
        )

        end = time.fromisoformat(
            format_time(section["end_time"])
        )

        while current_date <= end_date:

            event = Event()

            event.add("summary", section["course_code"])

            start_datetime = datetime.combine(
                current_date, start, tzinfo=cairo
            )

            end_datetime = datetime.combine(
                current_date, end, tzinfo=cairo
            )

            event.add(
                "dtstart",
                start_datetime.astimezone(timezone.utc)
            )

            event.add(
                "dtend",
                end_datetime.astimezone(timezone.utc)
            )

            event.add("dtstamp", datetime.now(timezone.utc))

            event.add("location", section["room"])

            event.add(
                "description",
                "Instructor: " + str(section["instructor"])
            )

            event_id = (
                str(section["section_id"])
                + str(current_date)
                + str(start)
            )

            event.add(
                "uid",
                str(uuid5(NAMESPACE_URL, event_id))
                + "@coursecompass"
            )

            calendar.add_component(event)

            current_date += timedelta(days=7)

    return calendar.to_ical()