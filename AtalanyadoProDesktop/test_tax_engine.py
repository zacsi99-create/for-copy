"""Átalányadó Pro: izolált adómotor regressziós tesztek.

Futtatás: python test_tax_engine.py
A teszt ideiglenes SQLite adatbázist használ. Az adóösszegek
nem minősülnek NAV által hitelesített elvárt eredménynek.
"""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tax_engine import TaxEngine


class TaxEngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "tax_test.sqlite"
        conn = self.connection()
        try:
            conn.executescript("""
                CREATE TABLE taxpayers(id INTEGER PRIMARY KEY, name TEXT);
                CREATE TABLE taxpayer_profiles(
                    taxpayer_id INTEGER, tax_year INTEGER, tax_mode TEXT,
                    expense_ratio INTEGER, vat_mode TEXT,
                    main_activity INTEGER, pensioner INTEGER,
                    insured_elsewhere INTEGER, student_full_time INTEGER,
                    disabled_benefit INTEGER, young_under_25 INTEGER,
                    mother_under_30 INTEGER, children_count INTEGER,
                    eligible_children_count INTEGER, family_allowance_mode TEXT,
                    family_allowance_override REAL,
                    guaranteed_wage_required INTEGER,
                    young_under_25_start_date TEXT, young_under_25_end_date TEXT,
                    mother_under_30_start_date TEXT, mother_under_30_end_date TEXT,
                    personal_allowance_start_date TEXT, personal_allowance_end_date TEXT
                );
                CREATE TABLE tax_settings(
                    tax_year INTEGER PRIMARY KEY, minimum_wage REAL,
                    guaranteed_wage REAL, annual_exempt_limit REAL,
                    tb_rate REAL, social_rate REAL, income_tax_rate REAL,
                    tax_credit_rate REAL, tb_minimum_base_multiplier REAL,
                    social_minimum_base_multiplier REAL,
                    family_allowance_1_child REAL,
                    family_allowance_2_children REAL,
                    family_allowance_3_children REAL,
                    young_under_25_monthly_amount REAL,
                    mother_under_30_monthly_amount REAL,
                    personal_allowance_monthly_amount REAL
                );
                CREATE TABLE invoices(id INTEGER PRIMARY KEY, taxpayer_id INTEGER);
                CREATE TABLE invoice_payments(
                    id INTEGER PRIMARY KEY, invoice_id INTEGER,
                    payment_date TEXT, amount REAL
                );
                CREATE TABLE insurance_periods(
                    id INTEGER PRIMARY KEY, taxpayer_id INTEGER,
                    date_from TEXT, date_to TEXT, insurance_status TEXT,
                    notes TEXT
                );
                INSERT INTO taxpayers VALUES(1, 'Teszt EV');
                INSERT INTO taxpayer_profiles VALUES(
                    1,2026,'Átalányadózó',45,'Alanyi mentes',
                    1,0,0,0,0,0,0,0,0,'AUTO',0,0,
                    NULL,NULL,NULL,NULL,NULL,NULL
                );
                INSERT INTO tax_settings VALUES(
                    2026,300000,350000,1900000,18.5,13,15,0,
                    1,1,100000,200000,300000,0,0,0
                );
                INSERT INTO insurance_periods(
                    taxpayer_id,date_from,date_to,insurance_status
                ) VALUES(1,'2026-01-01','2026-12-31','MAIN');
            """)
            conn.commit()
        finally:
            conn.close()
        self.patches = [
            patch("tax_engine.get_connection", side_effect=self.connection),
            patch("insurance_periods.get_connection", side_effect=self.connection),
        ]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

    def connection(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def set_status(self, status):
        conn = self.connection()
        try:
            conn.execute("UPDATE insurance_periods SET insurance_status=?", (status,))
            conn.commit()
        finally:
            conn.close()

    def add_payment(self, payment_date, amount):
        conn = self.connection()
        try:
            conn.execute("INSERT OR IGNORE INTO invoices VALUES(1,1)")
            conn.execute(
                "INSERT INTO invoice_payments(invoice_id,payment_date,amount) VALUES(1,?,?)",
                (payment_date, amount),
            )
            conn.commit()
        finally:
            conn.close()

    def test_zero_revenue_main_has_minimum_bases(self):
        result = TaxEngine(1, 2026).calculate()
        self.assertEqual(result["annual_revenue"], 0)
        self.assertGreater(result["tb_base"], 0)
        self.assertGreater(result["social_base"], 0)
        self.assertGreater(result["tb_tax"], 0)
        self.assertGreater(result["social_tax"], 0)

    def test_zero_revenue_secondary_has_no_minimum(self):
        self.set_status("SECONDARY")
        result = TaxEngine(1, 2026).calculate()
        self.assertEqual(result["tb_base"], 0)
        self.assertEqual(result["social_base"], 0)
        self.assertEqual(result["tb_tax"], 0)
        self.assertEqual(result["social_tax"], 0)

    def test_pensioner_has_no_tb_or_szocho(self):
        self.set_status("PENSIONER")
        self.add_payment("2026-01-15", 4000000)
        result = TaxEngine(1, 2026).calculate()
        self.assertEqual(result["tb_tax"], 0)
        self.assertEqual(result["social_tax"], 0)

    def test_cash_receipt_year(self):
        self.set_status("SECONDARY")
        self.add_payment("2026-01-15", 400000)
        self.add_payment("2027-01-15", 900000)
        result = TaxEngine(1, 2026).calculate()
        self.assertEqual(result["annual_revenue"], 400000)
        self.assertEqual(result["monthly_revenues"][1], 400000)
        self.assertEqual(sum(result["monthly_revenues"].values()), 400000)

    def test_monthly_totals_match_annual(self):
        self.set_status("SECONDARY")
        self.add_payment("2026-01-15", 1000000)
        self.add_payment("2026-07-15", 2000000)
        result = TaxEngine(1, 2026).calculate()
        self.assertEqual(
            sum(row["revenue"] for row in result["monthly_results"].values()),
            result["annual_revenue"],
        )

    def test_missing_insurance_periods_fail_closed(self):
        conn = self.connection()
        try:
            conn.execute("DELETE FROM insurance_periods")
            conn.commit()
        finally:
            conn.close()
        with self.assertRaises(ValueError):
            TaxEngine(1, 2026).calculate()

    def test_missing_annual_settings_fail_closed(self):
        conn = self.connection()
        try:
            conn.execute("DELETE FROM tax_settings")
            conn.commit()
        finally:
            conn.close()
        with self.assertRaises(ValueError):
            TaxEngine(1, 2026)

    def test_mixed_month_status_fail_closed(self):
        conn = self.connection()
        try:
            conn.execute("DELETE FROM insurance_periods")
            conn.execute("INSERT INTO insurance_periods(taxpayer_id,date_from,date_to,insurance_status) VALUES(1,'2026-01-01','2026-01-15','MAIN')")
            conn.execute("INSERT INTO insurance_periods(taxpayer_id,date_from,date_to,insurance_status) VALUES(1,'2026-01-16','2026-01-31','SECONDARY')")
            conn.execute("INSERT INTO insurance_periods(taxpayer_id,date_from,date_to,insurance_status) VALUES(1,'2026-02-01','2026-12-31','MAIN')")
            conn.commit()
        finally:
            conn.close()
        with self.assertRaises(ValueError):
            TaxEngine(1, 2026).calculate()

    def test_year_specific_rate_used(self):
        self.set_status("SECONDARY")
        self.add_payment("2026-01-15", 10000000)
        baseline = TaxEngine(1, 2026).calculate()
        conn = self.connection()
        try:
            conn.execute("UPDATE tax_settings SET income_tax_rate=10 WHERE tax_year=2026")
            conn.commit()
        finally:
            conn.close()
        changed = TaxEngine(1, 2026).calculate()
        self.assertLess(changed["gross_income_tax"], baseline["gross_income_tax"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
