from database import get_connection


class TaxEngine:

    def __init__(self, taxpayer_id: int, tax_year: int):

        self.taxpayer_id = taxpayer_id
        self.tax_year = tax_year

        self.taxpayer = self.load_taxpayer()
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
                "exempt_limit": 1200000,
                "pension_rate": 10,
                "health_rate": 7,
                "social_rate": 13,
                "income_rate": 15
            }

        return dict(row)

    def load_revenues(self):

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                tax_month,
                revenue
            FROM monthly_revenues
            WHERE taxpayer_id = ?
            AND tax_year = ?
            ORDER BY tax_month
            """,
            (
                self.taxpayer_id,
                self.tax_year
            )
        ).fetchall()

        conn.close()

        result = {}

        for month in range(1, 13):
            result[month] = 0

        for row in rows:
            result[row["tax_month"]] = row["revenue"]

        return result

    def get_annual_revenue(self):

        revenues = self.load_revenues()

        return sum(
            revenues.values()
        )

    def get_income_ratio(self):

        ratio = self.taxpayer.get(
            "expense_ratio",
            40
        )

        if ratio == 40:
            return 0.60

        if ratio == 80:
            return 0.20

        if ratio == 90:
            return 0.10

        return 0.60

    def calculate(self):

        annual_revenue = self.get_annual_revenue()

        income_ratio = self.get_income_ratio()

        exempt_limit = self.settings[
            "exempt_limit"
        ]

        pensioner = bool(
            self.taxpayer["pensioner"]
        )

        insured_elsewhere = bool(
            self.taxpayer["insured_elsewhere"]
        )

        income_base = (
            annual_revenue *
            income_ratio
        )

        taxable_income = max(
            0,
            income_base - exempt_limit
        )

        pension_tax = 0
        health_tax = 0
        social_tax = 0

        if not pensioner:

            if not insured_elsewhere:

                pension_tax = (
                    taxable_income *
                    self.settings["pension_rate"]
                    / 100
                )

                health_tax = (
                    taxable_income *
                    self.settings["health_rate"]
                    / 100
                )

            social_tax = (
                taxable_income *
                self.settings["social_rate"]
                / 100
            )

        income_tax = (
            taxable_income *
            self.settings["income_rate"]
            / 100
        )

        total_tax = (
            pension_tax +
            health_tax +
            social_tax +
            income_tax
        )

        net_income = (
            annual_revenue -
            total_tax
        )

        return {

            "taxpayer_id":
                self.taxpayer_id,

            "taxpayer_name":
                self.taxpayer["name"],

            "tax_year":
                self.tax_year,

            "annual_revenue":
                round(
                    annual_revenue,
                    0
                ),

            "income_ratio":
                income_ratio,

            "income_base":
                round(
                    income_base,
                    0
                ),

            "exempt_limit":
                exempt_limit,

            "taxable_income":
                round(
                    taxable_income,
                    0
                ),

            "pension_tax":
                round(
                    pension_tax,
                    0
                ),

            "health_tax":
                round(
                    health_tax,
                    0
                ),

            "social_tax":
                round(
                    social_tax,
                    0
                ),

            "income_tax":
                round(
                    income_tax,
                    0
                ),

            "total_tax":
                round(
                    total_tax,
                    0
                ),

            "net_income":
                round(
                    net_income,
                    0
                )
        }
