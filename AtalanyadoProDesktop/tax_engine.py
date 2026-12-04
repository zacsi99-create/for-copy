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

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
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

        result = {}

        for month in range(1, 13):
            result[month] = 0

        payments = self.load_payments()

        for payment in payments:

            payment_date = payment["payment_date"]

            year = int(
                payment_date[:4]
            )

            if year != self.tax_year:
                continue

            month = int(
                payment_date[5:7]
            )

            result[month] += (
                payment["amount"] or 0
            )

        return result

    def get_annual_revenue(self):

        monthly = (
            self.get_monthly_revenues()
        )

        return sum(
            monthly.values()
        )

    def update_invoice_statuses(self):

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

            total_paid = (
                paid["total_paid"] or 0
            )

            gross_amount = (
                invoice["gross_amount"] or 0
            )

            if total_paid == 0:

                status = "Open"

            elif total_paid < gross_amount:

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

        conn.commit()
        conn.close()

    def calculate(self):

        self.update_invoice_statuses()

        annual_revenue = (
            self.get_annual_revenue()
        )

        monthly_revenues = (
            self.get_monthly_revenues()
        )

        income_ratio = (
            self.get_income_ratio()
        )

        income_base = (
            annual_revenue *
            income_ratio
        )

        exempt_limit = (
            self.settings["exempt_limit"]
        )

        taxable_income = max(
            0,
            income_base - exempt_limit
        )

        pensioner = bool(
            self.profile["pensioner"]
        )

        insured_elsewhere = bool(
            self.profile["insured_elsewhere"]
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

        monthly_tax_relief = (
            self.profile[
                "monthly_tax_relief"
            ] or 0
        )

        annual_tax_relief = (
            monthly_tax_relief * 12
        )

        total_tax = max(
            0,
            total_tax - annual_tax_relief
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

            "expense_ratio":
                self.profile["expense_ratio"],

            "vat_mode":
                self.profile["vat_mode"],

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
                round(
                    exempt_limit,
                    0
                ),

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

            "annual_tax_relief":
                round(
                    annual_tax_relief,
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
            def get_invoice_balance(
        self,
        invoice_id
    ):

        conn = get_connection()

        invoice = conn.execute(
            """
            SELECT
                gross_amount
            FROM invoices
            WHERE id = ?
            """,
            (
                invoice_id,
            )
        ).fetchone()

        payments = conn.execute(
            """
            SELECT
                COALESCE(
                    SUM(amount),
                    0
                ) total_paid
            FROM invoice_payments
            WHERE invoice_id = ?
            """,
            (
                invoice_id,
            )
        ).fetchone()

        conn.close()

        gross_amount = (
            invoice["gross_amount"] or 0
        )

        total_paid = (
            payments["total_paid"] or 0
        )

        return {

            "gross_amount":
                gross_amount,

            "paid_amount":
                total_paid,

            "remaining_amount":
                gross_amount - total_paid
        }
