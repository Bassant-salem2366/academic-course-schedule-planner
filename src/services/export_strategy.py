from io import BytesIO
from datetime import date

from src.services.schedule_export import export_pdf, export_ics


class ExportStrategy:

    def export(self, data, schedule_type):

        raise NotImplementedError


class PDFExportStrategy(ExportStrategy):

    mimetype = "application/pdf"
    extension = ".pdf"

    def export(self, data, schedule_type):

        return export_pdf(
            data["sections"],
            schedule_type
        )


class ICSExportStrategy(ExportStrategy):

    mimetype = "text/calendar"
    extension = ".ics"

    def export(self, data, schedule_type):

        start_date = date.fromisoformat(
            str(data["start_date"])
        )

        end_date = date.fromisoformat(
            str(data["end_date"])
        )

        output = export_ics(
            data["sections"],
            start_date,
            end_date
        )

        return BytesIO(output)


class ScheduleExporter:

    def __init__(self, strategy):

        self.strategy = strategy

    def export(self, data, schedule_type):

        return self.strategy.export(
            data,
            schedule_type
        )