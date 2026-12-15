"""Offline tests for NAV review Excel export. Run: python test_nav_review_excel.py."""
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook
from nav_review_excel import NAVReviewExcel


def sample_summary():
    return {
        "total": 3, "ready": 1, "review": 1, "error": 1, "skipped": 0,
        "results": [
            {"invoice_number": "T-001", "status": "READY", "reason": "", "data": {
                "operation": "CREATE", "invoice_date": "2026-12-01",
                "customer_name": "Teszt Kft.", "customer_tax_number": "12345678",
                "currency": "HUF", "gross_amount": Decimal("1250000"),
                "original_invoice_number": "", "transaction_id": "TX-1"}},
            {"invoice_number": "T-002", "status": "REVIEW", "reason": "Devizás", "data": {
                "operation": "CREATE", "invoice_date": "2026-12-02",
                "currency": "EUR", "gross_amount": Decimal("1234.50"),
                "transaction_id": "TX-2"}},
            {"invoice_number": "T-003", "status": "ERROR", "reason": "Hiányzó összeg", "data": None},
        ],
    }


class TestNAVReviewExcel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "nav_review.xlsx"
        self.exporter = NAVReviewExcel("Teszt EV", 2026)

    def export_and_open(self, summary=None):
        self.exporter.export(sample_summary() if summary is None else summary, self.path)
        book = load_workbook(self.path, data_only=False)
        self.addCleanup(book.close)
        return book

    def test_creates_two_sheets(self):
        book = self.export_and_open()
        self.assertEqual(book.sheetnames, ["NAV számlaellenőrzés", "Összesítés"])

    def test_metadata(self):
        sheet = self.export_and_open().worksheets[0]
        self.assertEqual(sheet["B1"].value, "Teszt EV")
        self.assertEqual(sheet["B2"].value, 2026)

    def test_numeric_cells_no_spaces(self):
        sheet = self.export_and_open().worksheets[0]
        self.assertEqual(sheet["H6"].value, 1250000)
        self.assertEqual(sheet["H6"].data_type, "n")
        self.assertAlmostEqual(sheet["H7"].value, 1234.50)
        self.assertEqual(sheet["H7"].data_type, "n")
        self.assertIsNone(sheet["H8"].value)

    def test_status_and_headers(self):
        sheet = self.export_and_open().worksheets[0]
        self.assertEqual(sheet["A5"].value, "Számlaszám")
        self.assertEqual(sheet["B6"].value, "READY")
        self.assertEqual(sheet["B7"].value, "REVIEW")
        self.assertEqual(sheet["B8"].value, "ERROR")
        self.assertEqual(sheet.freeze_panes, "A6")
        self.assertEqual(sheet.auto_filter.ref, "A5:K8")

    def test_summary_counts_are_numbers(self):
        sheet = self.export_and_open()["Összesítés"]
        self.assertEqual([sheet.cell(r, 2).value for r in range(2, 7)], [3, 1, 1, 1, 0])
        self.assertTrue(all(sheet.cell(r, 2).data_type == "n" for r in range(2, 7)))

    def test_extension_added(self):
        path = Path(self.tmp.name) / "without_extension"
        returned = self.exporter.export(sample_summary(), path)
        self.assertTrue(returned.endswith(".xlsx"))
        self.assertTrue(path.with_suffix(".xlsx").is_file())

    def test_empty_list_rejected(self):
        with self.assertRaises(ValueError):
            self.exporter.export({"results": []}, self.path)
        self.assertFalse(self.path.exists())

    def test_invalid_amount_rejected(self):
        summary = sample_summary()
        summary["results"][0]["data"]["gross_amount"] = "NaN"
        with self.assertRaises(ValueError):
            self.exporter.export(summary, self.path)
        self.assertFalse(self.path.exists())

    def test_no_real_database_or_network(self):
        # A teszt csak ideiglenes könyvtárba ír; az exporter nem kap
        # adatbázis-kapcsolatot vagy NAV-azonosítókat.
        self.export_and_open()
        self.assertTrue(self.path.is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
