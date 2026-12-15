"""Átalányadó Pro: statikus modul-szerződés ellenőrzés.

Futtatás: python test_project_contracts.py
Nem importálja a GUI-t, nem olvas NAV titkokat, nem módosít adatbázist.
"""
import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent

CONTRACTS = {
    "database.py": {"get_connection", "initialize_database"},
    "app_context.py": {"get_current_taxpayer_id", "set_current_taxpayer_id"},
    "insurance_periods.py": {"InsurancePeriods"},
    "tax_engine.py": {"TaxEngine"},
    "revenue_reconciliation.py": {"RevenueReconciliation"},
    "nav_api_client.py": {"NAVApiClient"},
    "nav_online_invoice_service.py": {"NAVOnlineInvoiceService"},
    "nav_invoice_parser.py": {"NAVInvoiceParser"},
    "nav_invoice_review.py": {"NAVInvoiceReview"},
    "nav_import_service.py": {"InvoiceImportService"},
    "nav_review_excel.py": {"NAVReviewExcel"},
    "ui/main_window.py": {"MainWindow"},
    "ui/insurance_periods_widget.py": {"InsurancePeriodsWidget"},
    "ui/revenue_register_widget.py": {"RevenueRegisterWidget"},
    "ui/import_widget.py": {"ImportWidget"},
}
METHODS = {
    ("tax_engine.py", "TaxEngine"): {"calculate"},
    ("insurance_periods.py", "InsurancePeriods"): {
        "add_period", "delete_period", "get_periods", "validate_year"},
    ("revenue_reconciliation.py", "RevenueReconciliation"): {"reconcile"},
    ("nav_api_client.py", "NAVApiClient"): {"test_connection", "query_invoices"},
    ("nav_review_excel.py", "NAVReviewExcel"): {"export"},
    ("ui/insurance_periods_widget.py", "InsurancePeriodsWidget"): {"refresh_data"},
    ("ui/revenue_register_widget.py", "RevenueRegisterWidget"): {"refresh_data"},
    ("ui/import_widget.py", "ImportWidget"): {"refresh_data", "load_logs"},
}


def parsed(relative):
    path = ROOT / relative
    if not path.is_file():
        raise AssertionError(f"Hiányzó fájl: {relative}")
    return ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))


class ProjectContracts(unittest.TestCase):
    def test_expected_modules_and_exports(self):
        for filename, names in CONTRACTS.items():
            with self.subTest(file=filename):
                tree = parsed(filename)
                exported = {node.name for node in tree.body
                            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))}
                self.assertFalse(names - exported, f"{filename}: hiányzik {sorted(names - exported)}")

    def test_expected_class_methods(self):
        for (filename, class_name), names in METHODS.items():
            with self.subTest(file=filename, cls=class_name):
                tree = parsed(filename)
                classes = [node for node in tree.body
                           if isinstance(node, ast.ClassDef) and node.name == class_name]
                self.assertEqual(len(classes), 1, f"{filename}: nincs egyértelmű {class_name} osztály")
                methods = {node.name for node in classes[0].body
                           if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
                self.assertFalse(names - methods, f"{class_name}: hiányzik {sorted(names - methods)}")

    def test_widgets_do_not_import_main_window(self):
        # A korábbi körkörös import hibát előzzük meg.
        ui = ROOT / "ui"
        self.assertTrue(ui.is_dir(), "Hiányzik az ui könyvtár")
        for path in sorted(ui.glob("*_widget.py")):
            with self.subTest(file=path.name):
                tree = parsed(str(path.relative_to(ROOT)))
                for node in ast.walk(tree):
                    if isinstance(node, ast.ImportFrom):
                        self.assertNotEqual(
                            node.module, "ui.main_window",
                            f"{path.name}: körkörös import veszély"
                        )
                    if isinstance(node, ast.Import):
                        self.assertFalse(
                            any(alias.name == "ui.main_window" for alias in node.names),
                            f"{path.name}: körkörös import veszély"
                        )

    def test_main_window_registers_new_tabs(self):
        tree = parsed("ui/main_window.py")
        imported = {alias.name for node in ast.walk(tree)
                    if isinstance(node, ast.ImportFrom) for alias in node.names}
        self.assertIn("InsurancePeriodsWidget", imported)
        self.assertIn("RevenueRegisterWidget", imported)

    def test_import_widget_has_no_enabled_database_import(self):
        tree = parsed("ui/import_widget.py")
        # Csak statikus őr: nem bizonyítja, hogy minden írási út tiltott.
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "ENABLE_DATABASE_IMPORT":
                        self.assertIsInstance(node.value, ast.Constant)
                        self.assertIs(node.value.value, False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
