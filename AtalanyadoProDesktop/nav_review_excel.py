"""NAV ellenőrzési lista exportálása numerikus Excel-cellákkal."""
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


class NAVReviewExcel:
    HEADERS = (
        "Számlaszám", "Státusz", "NAV művelet", "Számla dátuma",
        "Partner", "Partner adószáma", "Pénznem", "Bruttó összeg",
        "Eredeti számla", "NAV tranzakció", "Ellenőrzési megjegyzés",
    )
    COLORS = {
        "READY": "E2F0D9", "REVIEW": "FFF2CC",
        "ERROR": "FCE4D6", "SKIPPED": "D9E1F2",
    }

    def __init__(self, taxpayer_name, tax_year):
        self.taxpayer_name = str(taxpayer_name)
        self.tax_year = int(tax_year)

    @staticmethod
    def excel_amount(value):
        if value is None or value == "":
            return None
        try:
            amount = Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise ValueError("Érvénytelen Excel-összeg.") from exc
        if not amount.is_finite():
            raise ValueError("Nem véges Excel-összeg.")
        return int(amount) if amount == amount.to_integral_value() else float(amount)

    @staticmethod
    def style_header(sheet, row):
        for cell in sheet[row]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(fill_type="solid", fgColor="17365D")
            cell.alignment = Alignment(horizontal="center")

    def export(self, summary, output_path):
        if not isinstance(summary, dict):
            raise ValueError("Hiányzó NAV ellenőrzési eredmény.")
        results = summary.get("results")
        if not isinstance(results, list) or not results:
            raise ValueError("Nincs exportálható ellenőrzési lista.")

        output_path = Path(output_path)
        if output_path.suffix.lower() != ".xlsx":
            output_path = output_path.with_suffix(".xlsx")

        book = Workbook()
        sheet = book.active
        sheet.title = "NAV számlaellenőrzés"
        sheet.append(["Vállalkozó", self.taxpayer_name])
        sheet.append(["Adóév", self.tax_year])
        sheet.append(["Export dátuma", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
        sheet.append([])
        sheet.append(list(self.HEADERS))
        self.style_header(sheet, 5)

        for item in results:
            data = item.get("data") or {}
            sheet.append([
                item.get("invoice_number", ""), item.get("status", ""),
                data.get("operation", ""), data.get("invoice_date", ""),
                data.get("customer_name", ""), data.get("customer_tax_number", ""),
                data.get("currency", ""), self.excel_amount(data.get("gross_amount")),
                data.get("original_invoice_number", ""), data.get("transaction_id", ""),
                item.get("reason", ""),
            ])
            row = sheet.max_row
            sheet.cell(row, 8).number_format = "0.00"
            status = item.get("status", "")
            if status in self.COLORS:
                sheet.cell(row, 2).fill = PatternFill(
                    fill_type="solid", fgColor=self.COLORS[status]
                )

        for i, width in enumerate((24, 16, 16, 18, 35, 22, 12, 20, 25, 35, 60), 1):
            sheet.column_dimensions[get_column_letter(i)].width = width
        sheet.freeze_panes = "A6"
        sheet.auto_filter.ref = f"A5:K{sheet.max_row}"

        overview = book.create_sheet("Összesítés")
        overview.append(["Megnevezés", "Darabszám"])
        self.style_header(overview, 1)
        for title, key in (
            ("Összes számla", "total"), ("Feldolgozható", "ready"),
            ("Ellenőrzendő", "review"), ("Hibás", "error"),
            ("Duplikált", "skipped"),
        ):
            overview.append([title, int(summary.get(key, 0))])
        overview.column_dimensions["A"].width = 28
        overview.column_dimensions["B"].width = 16
        overview.freeze_panes = "A2"

        book.save(output_path)
        return str(output_path)
