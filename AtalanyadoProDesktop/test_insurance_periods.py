"""Offline insurance-period tests with an isolated SQLite database.

Run: python test_insurance_periods.py
Does not access production data or NAV.
"""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from insurance_periods import InsurancePeriods


class InsurancePeriodsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "insurance_test.sqlite"
        connection = self.connection()
        try:
            connection.execute("CREATE TABLE taxpayers (id INTEGER PRIMARY KEY, name TEXT)")
            connection.executemany("INSERT INTO taxpayers VALUES (?, ?)", [(1, "Első EV"), (2, "Második EV")])
            connection.commit()
        finally:
            connection.close()
        patcher = patch("insurance_periods.get_connection", side_effect=self.connection)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.periods = InsurancePeriods(1, 2026)

    def connection(self):
        conn = sqlite3.connect(self.db)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def test_full_year_main_status(self):
        self.periods.add_period("2026-01-01", "2026-12-31", "MAIN")
        validation = self.periods.validate_year()
        self.assertTrue(validation["valid"])
        self.assertEqual(validation["missing_months"], [])
        self.assertEqual(validation["monthly_details"][1]["main_days"], 31)
        self.assertEqual(validation["monthly_details"][2]["main_days"], 28)

    def test_partial_month_counts_days(self):
        self.periods.add_period("2026-01-10", "2026-01-20", "SECONDARY")
        month = self.periods.get_month_details(1)
        self.assertEqual(month["secondary_days"], 11)
        self.assertEqual(month["unassigned_days"], 20)

    def test_transition_within_month(self):
        self.periods.add_period("2026-03-01", "2026-03-15", "MAIN")
        self.periods.add_period("2026-03-16", "2026-03-31", "STUDENT")
        month = self.periods.get_month_details(3)
        self.assertEqual(month["main_days"], 15)
        self.assertEqual(month["student_days"], 16)
        self.assertEqual(month["unassigned_days"], 0)

    def test_suspension_days(self):
        self.periods.add_period("2026-04-01", "2026-04-30", "SUSPENDED")
        month = self.periods.get_month_details(4)
        self.assertEqual(month["suspended_days"], 30)
        self.assertEqual(month["main_days"], 0)

    def test_overlap_rejected(self):
        self.periods.add_period("2026-05-01", "2026-05-20", "MAIN")
        with self.assertRaises(ValueError):
            self.periods.add_period("2026-05-20", "2026-05-31", "SECONDARY")
        self.assertEqual(len(self.periods.get_periods()), 1)

    def test_adjacent_periods_allowed(self):
        self.periods.add_period("2026-06-01", "2026-06-15", "MAIN")
        self.periods.add_period("2026-06-16", "2026-06-30", "SECONDARY")
        self.assertEqual(self.periods.get_month_details(6)["unassigned_days"], 0)

    def test_invalid_date_range_rejected(self):
        with self.assertRaises(ValueError):
            self.periods.add_period("2026-08-20", "2026-08-01", "MAIN")

    def test_invalid_status_rejected(self):
        with self.assertRaises(ValueError):
            self.periods.add_period("2026-01-01", "2026-01-31", "UNKNOWN")

    def test_missing_months_reported(self):
        self.periods.add_period("2026-01-01", "2026-01-31", "MAIN")
        validation = self.periods.validate_year()
        self.assertFalse(validation["valid"])
        self.assertNotIn(1, validation["missing_months"])
        self.assertIn(2, validation["missing_months"])

    def test_taxpayer_isolation(self):
        self.periods.add_period("2026-01-01", "2026-01-31", "MAIN")
        other = InsurancePeriods(2, 2026)
        self.assertEqual(other.get_month_details(1)["main_days"], 0)
        self.assertEqual(other.get_month_details(1)["unassigned_days"], 31)

    def test_delete_own_period(self):
        period_id = self.periods.add_period("2026-07-01", "2026-07-31", "MAIN")
        self.assertTrue(self.periods.delete_period(period_id))
        self.assertFalse(self.periods.delete_period(period_id))
        self.assertEqual(self.periods.get_month_details(7)["unassigned_days"], 31)

    def test_period_spanning_year_boundary(self):
        self.periods.add_period("2025-12-15", "2026-01-15", "MAIN")
        self.assertEqual(self.periods.get_month_details(1)["main_days"], 15)


if __name__ == "__main__":
    unittest.main(verbosity=2)
