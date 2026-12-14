"""Izolált bevételi egyeztetési tesztek. Nem érinti az éles adatbázist.

Futtatás: python test_revenue_reconciliation.py
"""
import sqlite3
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from revenue_reconciliation import RevenueReconciliation


class TestRevenueReconciliation(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        self._create_database()
        self.patcher = patch(
            "revenue_reconciliation.get_connection",
            side_effect=self._connection,
        )
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.addCleanup(self.temp_dir.cleanup)

    def _connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _create_database(self):
        conn = self._connection()
        try:
            conn.executescript("""
                CREATE TABLE taxpayers (
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL
                );
                CREATE TABLE partners (
                    id INTEGER PRIMARY KEY, taxpayer_id INTEGER NOT NULL,
                    name TEXT NOT NULL
                );
                CREATE TABLE invoices (
                    id INTEGER PRIMARY KEY, taxpayer_id INTEGER NOT NULL,
                    partner_id INTEGER, invoice_number TEXT NOT NULL,
                    invoice_date TEXT NOT NULL, gross_amount REAL NOT NULL,
                    currency TEXT DEFAULT 'HUF',
                    source_system TEXT DEFAULT 'MANUAL',
                    nav_invoice_operation TEXT
                );
                CREATE TABLE invoice_payments (
                    id INTEGER PRIMARY KEY, invoice_id INTEGER NOT NULL,
                    payment_date TEXT NOT NULL, amount REAL NOT NULL,
                    statement_number TEXT, statement_date TEXT
                );
                INSERT INTO taxpayers VALUES (1, 'Teszt EV');
                INSERT INTO taxpayers VALUES (2, 'Másik EV');
                INSERT INTO partners VALUES (1, 1, 'Vevő Kft.');
                INSERT INTO invoices VALUES
                    (1, 1, 1, 'T-001', '2026-01-10', 1000000, 'HUF', 'NAV', 'CREATE'),
                    (2, 1, 1, 'T-002', '2026-02-10', 200000, 'HUF', 'NAV', 'CREATE'),
                    (3, 2, NULL, 'OTHER-001', '2026-01-11', 900000, 'HUF', 'NAV', 'CREATE');
                INSERT INTO invoice_payments VALUES
                    (1, 1, '2026-01-20', 400000, 'K-01', '2026-01-31'),
                    (2, 1, '2026-02-20', 600000, 'K-02', '2026-02-28'),
                    (3, 2, '2027-01-05', 200000, 'K-03', '2027-01-31'),
                    (4, 3, '2026-01-20', 900000, 'OTHER', '2026-01-31');
            """)
            conn.commit()
        finally:
            conn.close()

    def test_annual_revenue_uses_payment_date(self):
        result = RevenueReconciliation(1, 2026).reconcile()
        self.assertEqual(result["annual_revenue"], Decimal("1000000"))
        self.assertEqual(result["monthly_revenues"][1], Decimal("400000"))
        self.assertEqual(result["monthly_revenues"][2], Decimal("600000"))
        self.assertEqual(result["monthly_revenues"][3], Decimal("0"))

    def test_taxpayer_isolation(self):
        first = RevenueReconciliation(1, 2026).reconcile()
        second = RevenueReconciliation(2, 2026).reconcile()
        self.assertEqual(first["total_invoices"], 2)
        self.assertEqual(second["total_invoices"], 1)
        self.assertEqual(second["annual_revenue"], Decimal("900000"))

    def test_invoice_balance_and_partial_payment(self):
        result = RevenueReconciliation(1, 2026).reconcile()
        self.assertEqual(result["paid_invoices"], 1)
        self.assertEqual(result["open_invoices"], 0)
        self.assertEqual(result["partial_invoices"], 1)
        invoice = RevenueReconciliation(1, 2026).get_invoice_balance(1)
        self.assertEqual(invoice["remaining_amount"], Decimal("0"))

    def test_cross_year_payment(self):
        result = RevenueReconciliation(1, 2027).reconcile()
        self.assertEqual(result["annual_revenue"], Decimal("200000"))
        self.assertEqual(result["monthly_revenues"][1], Decimal("200000"))

    def test_overpayment_flagged(self):
        conn = self._connection()
        try:
            conn.execute(
                "INSERT INTO invoice_payments VALUES (?, ?, ?, ?, ?, ?)",
                (5, 1, '2026-03-01', 10000, 'K-04', '2026-03-31'),
            )
            conn.commit()
        finally:
            conn.close()
        result = RevenueReconciliation(1, 2026).reconcile()
        self.assertEqual(result["overpaid_invoices"], 1)
        self.assertTrue(any("meghaladja" in issue for row in result["results"] for issue in row["issues"]))

    def test_missing_statement_number_flagged(self):
        conn = self._connection()
        try:
            conn.execute("UPDATE invoice_payments SET statement_number=NULL WHERE id=1")
            conn.commit()
        finally:
            conn.close()
        result = RevenueReconciliation(1, 2026).reconcile()
        self.assertGreater(result["review_invoices"], 0)
        self.assertTrue(any("kivonatszám" in issue for row in result["results"] for issue in row["issues"]))

    def test_no_database_writes(self):
        conn = self._connection()
        try:
            before = conn.execute("SELECT COUNT(*) FROM invoice_payments").fetchone()[0]
        finally:
            conn.close()
        RevenueReconciliation(1, 2026).reconcile()
        conn = self._connection()
        try:
            after = conn.execute("SELECT COUNT(*) FROM invoice_payments").fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main(verbosity=2)
