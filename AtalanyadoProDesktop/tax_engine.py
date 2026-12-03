from database import get_connection


class TaxEngine:

    def __init__(self, taxpayer_id: int, tax_year: int):

        self.taxpayer_id = taxpayer_id
        self.tax_year = tax_year

        self.taxpayer = self.load_taxpayer()
        self.profile = self.load_profile()
        self.settings = self.load_settings()

    def load_taxpayer(self):

        conn = get_connection()

        row = conn.execute(
            """
            SELECT *
            FROM taxpayers
            WHERE id = ?
            """,
            (self.taxpayer_id,)
        ).fetchone()

        conn.close()

        if row is None:
            raise Exception("Adózó nem található.")

        return dict(row)

    def load_profile(self):

        conn = get_connection()

        row = conn.execute(
            """
            SELECT *
            FROM taxpayer_profiles
            WHERE taxpayer_id = ?
            AND tax_year = ?
            """,
            (
                self.taxpayer_id,
                self.tax_year
            )
        ).fetchone()

        conn.close()

        if row is None:
            raise Exception(
                f"Nincs {self.tax_year}. évi adózási profil."
            )

        return dict(row)

    def load_settings(self):

        conn = get_connection()

        row = conn.execute(
            """
            SELECT *
            FROM tax_settings
            WHERE tax_year = ?
            """,
            (self.tax_year,)
        ).fetchone()

        conn.close()

        if row is None:

            return {
                "minimum_wage": 290800,
                "guaranteed_wage": 348800,
                "exempt_limit": 1200000,
                "pension_rate": 10,
                "health_rate": 7,
                "social_rate": 13,
                "income_rate": 15
            }

        return dict(row)

    def get_income_ratio(self):

        expense_ratio = self.profile[
            "expense_ratio"
        ]

        if expense_ratio == 40:
            return 0.60

        if expense_ratio == 80:
            return 0.20

        if expense_ratio == 90:
            return 0.10

        return 0.60

    def load_payments(self):

        conn = get
