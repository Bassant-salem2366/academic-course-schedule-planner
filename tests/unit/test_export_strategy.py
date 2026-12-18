from unittest.mock import Mock

from src.app import app

from src.services.export_strategy import (
    ExportStrategy,
    PDFExportStrategy,
    ICSExportStrategy,
    ScheduleExporter
)


def make_data():

    return {
        "sections": [
            {
                "course_code": "CSAI203",
                "section_id": 1,
                "day": "Sunday",
                "start_time": "09:00",
                "end_time": "11:00",
                "room": "Room 101",
                "instructor": "Dr. Ahmed"
            }
        ],
        "start_date": "2027-02-07",
        "end_date": "2027-02-21"
    }


def test_pdf_strategy():

    exporter = ScheduleExporter(
        PDFExportStrategy()
    )

    output = exporter.export(make_data(), "draft")

    assert output.read(4) == b"%PDF"


def test_ics_strategy():

    exporter = ScheduleExporter(
        ICSExportStrategy()
    )

    output = exporter.export(make_data(), "registered")

    assert b"BEGIN:VCALENDAR" in output.read()


def test_mock_strategy():

    strategy = Mock(spec=ExportStrategy)

    strategy.export.return_value = "Exported schedule"

    exporter = ScheduleExporter(strategy)

    data = make_data()

    result = exporter.export(data, "draft")

    assert result == "Exported schedule"

    strategy.export.assert_called_once_with(data, "draft")


def test_change_strategy():

    exporter = ScheduleExporter(
        PDFExportStrategy()
    )

    pdf = exporter.export(make_data(), "draft")

    exporter.strategy = ICSExportStrategy()

    ics = exporter.export(make_data(), "draft")

    assert pdf.read(4) == b"%PDF"

    assert b"BEGIN:VCALENDAR" in ics.read()