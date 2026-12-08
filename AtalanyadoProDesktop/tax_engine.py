from database import get_connection


class TaxEngine:

    def __init__(
        self,
        taxpayer_id,
        tax_year
    ):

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
            (
                self.taxpayer_id,
            )
        ).fetchone()

        conn.close()

        if row is None:

            raise Exception(
                "Adózó nem található."
            )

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
            (
                self.tax_year,
            )
        ).fetchone()

        conn.close()

        if row:

            return dict(row)

        return {

            "minimum_wage": 290800,

            "guaranteed_wage": 348800,

            "annual_exempt_limit": 1200000,

            "tb_rate": 18.5,

            "social_rate": 13,

            "income_tax_rate": 15,

            "tax_credit_rate": 0,

            "tb_minimum_base_multiplier": 1.0,

            "social_minimum_base_multiplier": 1.125,

            "family_allowance_1_child": 66670,

            "family_allowance_2_children": 133330,

            "family_allowance_3_children": 220000,

            "young_under_25_monthly_amount": 0,

            "mother_under_30_monthly_amount": 0,

            "personal_allowance_monthly_amount": 0
        }

    def update_invoice_statuses(self):

        conn = get_connection()

        invoices = conn.execute(
            """
            SELECT
                id,
                gross_amount
            FROM invoices
            WHERE taxpayer_id = ?
            """,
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
                """,
                (
                    invoice["id"],
                )
            ).fetchone()

            total_paid = (
                paid["total_paid"]
            )

            gross_amount = (
                invoice["gross_amount"]
            )

            if total_paid <= 0:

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
                """,
                (
                    status,
                    invoice["id"]
                )
            )

        conn.commit()
        conn.close()

    def load_payments(self):

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                ip.payment_date,
                ip.amount
            FROM invoice_payments ip
            JOIN invoices i
                ON ip.invoice_id = i.id
            WHERE i.taxpayer_id = ?
            """,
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

            payment_date = (
                payment["payment_date"]
            )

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

        return sum(
            self.get_monthly_revenues().values()
        )

    def get_income_ratio(self):

        ratio = self.profile[
            "expense_ratio"
        ]

        if ratio == 40:
            return 0.60

        if ratio == 80:
            return 0.20

        if ratio == 90:
            return 0.10

        return 0.60

    def calculate_family_allowance(self):

        mode = self.profile.get(
            "family_allowance_mode",
            "AUTO"
        )

        if mode == "MANUAL":

            return (
                self.profile.get(
                    "family_allowance_override",
                    0
                ) * 12
            )

        eligible = self.profile.get(
            "eligible_children_count",
            0
        )

        if eligible <= 0:
            return 0

        if eligible == 1:

            return (
                self.settings[
                    "family_allowance_1_child"
                ] * 12
            )

        if eligible == 2:

            return (
                self.settings[
                    "family_allowance_2_children"
                ] * 12
            )

        return (
            self.settings[
                "family_allowance_3_children"
            ] * 12
        )

    def calculate_young_under_25_allowance(self):

        if not self.profile.get(
            "young_under_25",
            0
        ):
            return 0

        return (
            self.settings[
                "young_under_25_monthly_amount"
            ] * 12
        )

    def calculate_mother_under_30_allowance(self):

        if not self.profile.get(
            "mother_under_30",
            0
        ):
            return 0

        return (
            self.settings[
                "mother_under_30_monthly_amount"
            ] * 12
        )

    def calculate_personal_allowance(self):

        if not self.profile.get(
            "disabled_benefit",
            0
        ):
            return 0

        return (
            self.settings[
                "personal_allowance_monthly_amount"
            ] * 12
        )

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
            self.settings[
                "annual_exempt_limit"
            ]
        )

        taxable_income = max(
            0,
            income_base - exempt_limit
        )

        main_activity = bool(
            self.profile.get(
                "main_activity",
                1
            )
        )

        pensioner = bool(
            self.profile.get(
                "pensioner",
                0
            )
        )

        student = bool(
            self.profile.get(
                "student_full_time",
                0
            )
        )

        employed_elsewhere = bool(
            self.profile.get(
                "insured_elsewhere",
                0
            )
        )

        minimum_tb_base = (

            self.settings[
                "minimum_wage"
            ]

            *

            self.settings[
                "tb_minimum_base_multiplier"
            ]
        )

        minimum_social_base = (

            self.settings[
                "minimum_wage"
            ]

            *

            self.settings[
                "social_minimum_base_multiplier"
            ]
        )

        tb_base = taxable_income
        social_base = taxable_income

        if (
            main_activity
            and not pensioner
            and not student
            and not employed_elsewhere
        ):

            tb_base = max(
                taxable_income,
                minimum_tb_base
            )

            social_base = max(
                taxable_income,
                minimum_social_base
            )

        tb_tax = 0

        if (
            not pensioner
            and not student
        ):

            tb_tax = (
                tb_base
                *
                self.settings["tb_rate"]
                / 100
            )

        social_tax = 0

        if not pensioner:

            social_tax = (
                social_base
                *
                self.settings[
                    "social_rate"
                ]
                / 100
            )

        gross_income_tax = (

            taxable_income
            *
            self.settings[
                "income_tax_rate"
            ]
            / 100
        )

        tax_credit = (

            taxable_income
            *
            self.settings[
                "tax_credit_rate"
            ]
            / 100
        )

        annual_family_allowance = (
            self.calculate_family_allowance()
        )

        annual_young_under_25_allowance = (
            self.calculate_young_under_25_allowance()
        )

        annual_mother_under_30_allowance = (
            self.calculate_mother_under_30_allowance()
        )

        annual_personal_allowance = (
            self.calculate_personal_allowance()
        )

        income_tax = max(
            0,

            gross_income_tax

            - tax_credit

            - annual_family_allowance

            - annual_young_under_25_allowance

            - annual_mother_under_30_allowance

            - annual_personal_allowance
        )

        total_tax = (
            tb_tax
            + social_tax
            + income_tax
        )

        net_income = (
            annual_revenue
            - total_tax
        )

        return {

            "taxpayer_id":
                self.taxpayer_id,

            "taxpayer_name":
                self.taxpayer["name"],

            "tax_year":
                self.tax_year,

            "expense_ratio":
                self.profile[
                    "expense_ratio"
                ],

            "vat_mode":
                self.profile[
                    "vat_mode"
                ],

            "children_count":
                self.profile.get(
                    "children_count",
                    0
                ),

            "eligible_children_count":
                self.profile.get(
                    "eligible_children_count",
                    0
                ),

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

            "tb_base":
                round(
                    tb_base,
                    0
                ),

            "social_base":
                round(
                    social_base,
                    0
                ),

            "tb_tax":
                round(
                    tb_tax,
                    0
                ),

            "social_tax":
                round(
                    social_tax,
                    0
                ),

            "gross_income_tax":
                round(
                    gross_income_tax,
                    0
                ),

            "tax_credit":
                round(
                    tax_credit,
                    0
                ),

            "annual_family_allowance":
                round(
                    annual_family_allowance,
                    0
                ),

            "annual_young_under_25_allowance":
                round(
                    annual_young_under_25_allowance,
                    0
                ),

            "annual_mother_under_30_allowance":
                round(
                    annual_mother_under_30_allowance,
                    0
                ),

            "annual_personal_allowance":
                round(
                    annual_personal_allowance,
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
