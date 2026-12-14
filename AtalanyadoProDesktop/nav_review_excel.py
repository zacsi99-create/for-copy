from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


class NAVReviewExcel:

    HEADERS = [
        "Számlaszám",
        "Státusz",
        "NAV művelet",
        "Számla dátuma",
        "Partner",
        "Partner adószáma",
        "Pénznem",
        "Bruttó összeg",
        "Eredeti számla",
        "NAV tranzakció",
        "Ellenőrzési megjegyzés"
    ]

    def __init__(self, taxpayer_name, tax_year):
        self.taxpayer_name = taxpayer_name
        self.tax_year = int(tax_year)

    @staticmethod
    def excel_amount(value):

        if value is None or value == "":
            return None

        try:
            amount = Decimal(str(value))
        except (InvalidOperation, TypeError) as ex:
            raise ValueError(
                "Érvénytelen Excel-összeg."
            ) from ex

        if not amount.is_finite():
            raise ValueError(
                "Érvénytelen Excel-összeg."
            )

        if amount == amount.to_integral_value():
            return int(amount)

        return float(amount)

    def export(self, summary, output_path):

        if not isinstance(summary, dict):
            raise ValueError(
                "Hiányzó NAV ellenőrzési eredmény."
            )

        results = summary.get("results", [])

        if not results:
            raise ValueError(
                "Nincs exportálható számla."
            )

        output_path = Path(output_path)

        if output_path.suffix.lower() != ".xlsx":
            output_path = output_path.with_suffix(".xlsx")

        workbook = Workbook()

        sheet = workbook.active
        sheet.title = "NAV számlaellenőrzés"

        sheet.append([
            "Vállalkozó",
            self.taxpayer_name
        ])

        sheet.append([
            "Adóév",
            self.tax_year
        ])

        sheet.append([
            "Export dátuma",
            datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        ])

        sheet.append([])

        for column, header in enumerate(
            self.HEADERS, start=1
        ):
            cell = sheet.cell(
                row=5,
                column=column,
                value=header
            )

            cell.font = Font(
                bold=True,
                color="FFFFFF"
            )

            cell.fill = PatternFill(
                fill_type="solid",
                fgColor="17365D"
            )

            cell.alignment = Alignment(
                horizontal="center"
            )

        colors = {
            "READY": "E2F0D9",
            "REVIEW": "FFF2CC",
            "ERROR": "FCE4D6",
            "SKIPPED": "D9E1F2"
        }

        for item in results:

            data = item.get("data") or {}

            row = [
                item.get("invoice_number", ""),
                item.get("status", ""),
                data.get("operation", ""),
                data.get("invoice_date", ""),
                data.get("customer_name", ""),
                data.get("customer_tax_number", ""),
                data.get("currency", ""),
                self.excel_amount(
                    data.get("gross_amount")
                ),
                data.get(
                    "original_invoice_number", ""
                ),
                data.get("transaction_id", ""),
                item.get("reason", "")
            ]

            sheet.append(row)

            current_row = sheet.max_row

            amount_cell = sheet.cell(
                row=current_row,
                column=8
            )

            amount_cell.number_format = "0.00"

            status = item.get("status", "")

            if status in colors:
                sheet.cell(
                    row=current_row,
                    column=2
                ).fill = PatternFill(
                    fill_type="solid",
                    fgColor=colors[status]
                )

        widths = [
            24, 16, 16, 18, 35, 22,
            12, 20, 25, 35, 60
        ]

        for index, width in enumerate(
            widths, start=1
        ):
            sheet.column_dimensions[
                get_column_letter(index)
            ].width = width

        sheet.freeze_panes = "A6"
        sheet.auto_filter.ref = (
            f"A5:K{sheet.max_row}"
        )

        summary_sheet = workbook.create_sheet(
            "Összesítés"
        )

        summary_sheet.append([
            "Megnevezés",
            "Darabszám"
        ])

        summary_rows = [
            ("Összes számla", summary.get("total", 0)),
            ("Feldolgozható", summary.get("ready", 0)),
            ("Ellenőrzendő", summary.get("review", 0)),
            ("Hibás", summary.get("error", 0)),
            ("Duplikált", summary.get("skipped", 0))
        ]

        for label, count in summary_rows:
            summary_sheet.append([label, count])

        summary_sheet.column_dimensions["A"].width = 28
        summary_sheet.column_dimensions["B"].width = 16

        for cell in summary_sheetcell.font = Font(bold=True)

        workbook.save(output_path)

        return str(output_path)
