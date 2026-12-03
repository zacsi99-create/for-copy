from database import get_connection


class TaxEngine:

    def __init__(self, tax_year: int):
        self.tax_year = tax_year
        self.settings = self._load_settings()

    def _load_settings(self):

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
                "exempt_limit": 0,
                "pension_rate": 10,
                "health_rate": 7,
                "social_rate": 13,
                "income_rate": 15
            }

        return dict(row)

    def calculate(
        self,
        annual_revenue: float
    ):

        exempt_limit = self.settings["exempt_limit"]

        pension_rate = self.settings["pension_rate"]

        health_rate = self.settings["health_rate"]

        social_rate = self.settings["social_rate"]

        income_rate = self.settings["income_rate"]

        taxable_income = max(
            0,
            annual_revenue - exempt_limit
        )

        pension_tax = taxable_income * pension_rate / 100

        health_tax = taxable_income * health_rate / 100

        social_tax = taxable_income * social_rate / 100

        income_tax = taxable_income * income_rate / 100

        total_tax = (
            pension_tax
            + health_tax
            + social_tax
            + income_tax
        )

        return {
            "revenue": annual_revenue,
            "taxable_income": taxable_income,
            "pension_tax": pension_tax,
            "health_tax": health_tax,
            "social_tax": social_tax,
            "income_tax": income_tax,
            "total_tax": total_tax,
            "net_income": annual_revenue - total_tax
        }
