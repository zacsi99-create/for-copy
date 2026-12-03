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

    def load_payments(self):

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                id,
                payment_date,
                amount
            FROM invoice_payments
            WHERE taxpayer_id = ?
            """
            ,
            (
                self.taxpayer_id,
            )
        ).fetchall()

        conn.close()

        return rows

    def get_monthly_revenues(self):

        revenues = {}

        for month in range(1, 13):
            revenues[month] = 0

        payments = self.load_payments()

        for row in payments:

            payment_date = row["payment_date"]

            payment_year = int(
                payment_date[:4]
            )

            if payment_year != self.tax_year:
                continue

            payment_month = int(
                payment_date[5:7]
            )

            revenues[payment_month] += (
                row["amount"] or 0
            )

        return revenues

    def get_annual_revenue(self):

        revenues = self.get_monthly_revenues()

        return sum(
            revenues.values()
        )

    def calculate_invoice_statuses(self):

        conn = get_connection()

        invoices = conn.execute(
            """
            SELECT
                id,
                gross_amount
            FROM invoices
            WHERE taxpayer_id = ?
            """
            ,
            (
                self.taxpayer_id,
            )
        ).fetchall()

        result = []

        for invoice in invoices:

            paid = conn.execute(
                """
                SELECT
                    COALESCE(
                        SUM(amount),
                        0
                    ) total_paid
                FROM invoice_payments
                WHERE invoice_id = ?
                """
                ,
                (
                    invoice["id"],
                )
            ).fetchone()

            paid_amount = (
                paid["total_paid"] or 0
            )

            invoice_amount = (
                invoice["gross_amount"] or 0
            )

            if paid_amount <= 0:

                status = "Open"

            elif paid_amount < invoice_amount:

                status = "Partially Paid"

            else:

                status = "Paid"

            conn.execute(
                """
                UPDATE invoices
                SET status = ?
                WHERE id = ?
                """
                ,
                (
                    status,
                    invoice["id"]
                )
            )

            result.append({

                "invoice_id":
                    invoice["id"],

                "invoice_amount":
                    invoice_amount,

                "paid_amount":
                    paid_amount,

                "status":
                    status
            })

        conn.commit()
        conn.close()

        return result

    def calculate(self):

        self.calculate_invoice_statuses()

        annual_revenue = (
            self.get_annual_revenue()
        )

        monthly_revenues = (
            self.get_monthly_revenues()
        )

        income_ratio = (
            self.get_income_ratio()
        )

        exempt_limit = (
            self.settings["exempt_limit"]
        )

        income_base = (
            annual_revenue *
            income_ratio
        )

        taxable_income = max(
            0,
            income_base - exempt_limit
        )

        pensioner = bool(
            self.taxpayer.get(
                "pensioner",
                0
            )
        )

        insured_elsewhere = bool(
            self.taxpayer.get(
                "insured_elsewhere",
                0
            )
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

            "monthly_revenues":
                monthly_revenues,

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
