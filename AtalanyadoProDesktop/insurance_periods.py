import sqlite3
from datetime import date, timedelta
from calendar import monthrange

from database import get_connection


class InsurancePeriods:

    STATUSES = {
        "MAIN": "Főállású",
        "SECONDARY": "36 órás munkaviszony",
        "STUDENT": "Nappali tagozatos hallgató",
        "PENSIONER": "Nyugdíjas",
        "SUSPENDED": "Szüneteltetett"
    }

    def __init__(self, taxpayer_id, tax_year):
        self.taxpayer_id = int(taxpayer_id)
        self.tax_year = int(tax_year)

        self.initialize_table()

    def initialize_table(self):

        conn = get_connection()

        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS
                insurance_periods (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    taxpayer_id INTEGER NOT NULL,

                    date_from TEXT NOT NULL,
                    date_to TEXT NOT NULL,

                    insurance_status TEXT NOT NULL,

                    notes TEXT,

                    FOREIGN KEY (taxpayer_id)
                    REFERENCES taxpayers(id),

                    CHECK (date_from <= date_to),

                    CHECK (
                        insurance_status IN (
                            'MAIN',
                            'SECONDARY',
                            'STUDENT',
                            'PENSIONER',
                            'SUSPENDED'
                        )
                    )
                )
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_insurance_periods_taxpayer
                ON insurance_periods (
                    taxpayer_id,
                    date_from,
                    date_to
                )
            """)

            conn.commit()

        finally:
            conn.close()

    def add_period(
        self,
        date_from,
        date_to,
        insurance_status,
        notes=""
    ):

        if insurance_status not in self.STATUSES:
            raise ValueError(
                "Érvénytelen biztosítási jogállás."
            )

        start = date.fromisoformat(date_from)
        end = date.fromisoformat(date_to)

        if start > end:
            raise ValueError(
                "A kezdődátum nem lehet későbbi "
                "a záródátumnál."
            )

        conn = get_connection()

        try:
            overlapping = conn.execute(
                """
                SELECT id
                FROM insurance_periods
                WHERE taxpayer_id = ?
                  AND date_from <= ?
                  AND date_to >= ?
                LIMIT 1
                """,
                (
                    self.taxpayer_id,
                    date_to,
                    date_from
                )
            ).fetchone()

            if overlapping:
                raise ValueError(
                    "Az időszak átfed egy már "
                    "rögzített jogviszonnyal."
                )

            cursor = conn.execute(
                """
                INSERT INTO insurance_periods (
                    taxpayer_id,
                    date_from,
                    date_to,
                    insurance_status,
                    notes
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    self.taxpayer_id,
                    date_from,
                    date_to,
                    insurance_status,
                    notes
                )
            )

            conn.commit()

            return cursor.lastrowid

        finally:
            conn.close()

    def delete_period(self, period_id):

        conn = get_connection()

        try:
            cursor = conn.execute(
                """
                DELETE FROM insurance_periods
                WHERE id = ?
                  AND taxpayer_id = ?
                """,
                (
                    period_id,
                    self.taxpayer_id
                )
            )

            conn.commit()

            return cursor.rowcount > 0

        finally:
            conn.close()

    def get_periods(self):

        conn = get_connection()

        try:
            rows = conn.execute(
                """
                SELECT *
                FROM insurance_periods
                WHERE taxpayer_id = ?
                  AND date_from <= ?
                  AND date_to >= ?
                ORDER BY date_from
                """,
                (
                    self.taxpayer_id,
                    f"{self.tax_year}-12-31",
                    f"{self.tax_year}-01-01"
                )
            ).fetchall()

            return [dict(row) for row in rows]

        finally:
            conn.close()

    def get_month_details(self, month):

        if not 1 <= month <= 12:
            raise ValueError(
                "Érvénytelen hónap."
            )

        days_in_month = monthrange(
            self.tax_year,
            month
        )[1]

        first_day = date(
            self.tax_year,
            month,
            1
        )

        last_day = date(
            self.tax_year,
            month,
            days_in_month
        )

        result = {
            "month": month,
            "calendar_days": days_in_month,
            "main_days": 0,
            "secondary_days": 0,
            "student_days": 0,
            "pensioner_days": 0,
            "suspended_days": 0,
            "unassigned_days": days_in_month
        }

        mapping = {
            "MAIN": "main_days",
            "SECONDARY": "secondary_days",
            "STUDENT": "student_days",
            "PENSIONER": "pensioner_days",
            "SUSPENDED": "suspended_days"
        }

        periods = self.get_periods()

        assigned_days = set()

        for period in periods:

            period_start = date.fromisoformat(
                period["date_from"]
            )

            period_end = date.fromisoformat(
                period["date_to"]
            )

            start = max(
                first_day,
                period_start
            )

            end = min(
                last_day,
                period_end
            )

            if start > end:
                continue

            current = start

            while current <= end:

                if current in assigned_days:
                    raise ValueError(
                        "Átfedő biztosítási időszak."
                    )

                assigned_days.add(current)

                field = mapping[
                    period["insurance_status"]
                ]

                result[field] += 1

                current += timedelta(days=1)

        result["unassigned_days"] = (
            days_in_month - len(assigned_days)
        )

        return result

    def get_annual_details(self):

        return {
            month: self.get_month_details(month)
            for month in range(1, 13)
        }

    def validate_year(self):

        details = self.get_annual_details()

        missing = [
            month
            for month, data in details.items()
            if data["unassigned_days"] > 0
        ]

        return {
            "valid": len(missing) == 0,
            "missing_months": missing,
            "monthly_details": details
        }
