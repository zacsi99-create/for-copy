from datetime import date
from decimal import Decimal, ROUND_HALF_UP


from database import get_connection


def D(value):
    if value is None:
        return Decimal("0")
    return Decimal(str(value))


def ft(value):
    return int(
        D(value).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def money(value):
    return max(Decimal("0"), D(value))


class TaxEngine:

    def __init__(self, taxpayer_id, tax_year):

        self.taxpayer_id = int(taxpayer_id)
        self.tax_year = int(tax_year)

        self.taxpayer = self.load_taxpayer()
        self.profile = self.load_profile()
        self.settings = self.load_settings()

        self.validate_settings()

    def load_taxpayer(self):

        conn = get_connection()

        try:
            row = conn.execute(
                """
                SELECT *
                FROM taxpayers
                WHERE id = ?
                """,
                (self.taxpayer_id,)
            ).fetchone()
        finally:
            conn.close()

        if row is None:
            raise ValueError(
                "A vállalkozó nem található."
            )

        return dict(row)

    def load_profile(self):

        conn = get_connection()

        try:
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
        finally:
            conn.close()

        if row is None:
            raise ValueError(
                f"Nincs {self.tax_year}. évi adózási profil."
            )

        return dict(row)

    def load_settings(self):

        conn = get_connection()

        try:
            row = conn.execute(
                """
                SELECT *
                FROM tax_settings
                WHERE tax_year = ?
                """,
                (self.tax_year,)
            ).fetchone()
        finally:
            conn.close()

        if row is None:
            raise ValueError(
                f"Nincsenek rögzítve a "
                f"{self.tax_year}. évi adóparaméterek."
            )

        return dict(row)

    def setting(self, name):

        value = self.settings.get(name)

        if value is None:
            raise ValueError(
                f"Hiányzó éves adóparaméter: {name}"
            )

        return D(value)

    def validate_settings(self):

        required = [
            "minimum_wage",
            "guaranteed_wage",
            "annual_exempt_limit",
            "tb_rate",
            "social_rate",
            "income_tax_rate",
            "tax_credit_rate",
            "tb_minimum_base_multiplier",
            "social_minimum_base_multiplier",
            "family_allowance_1_child",
            "family_allowance_2_children",
            "family_allowance_3_children",
            "young_under_25_monthly_amount",
            "mother_under_30_monthly_amount",
            "personal_allowance_monthly_amount"
        ]

        for name in required:
            value = self.setting(name)

            if value < 0:
                raise ValueError(
                    f"Negatív adóparaméter: {name}"
                )

        if self.setting("minimum_wage") <= 0:
            raise ValueError(
                "A minimálbér nem lehet nulla."
            )

        if self.tax_year >= 2026:
            if (
                self.setting(
                    "social_minimum_base_multiplier"
                ) != D(1)
            ):
                raise ValueError(
                    "2026-tól a szocho minimumalap "
                    "szorzója 1,0. Javítsd a "
                    "Beállítások képernyőn."
                )

    def get_income_ratio(self):

        expense_ratio = self.profile.get(
            "expense_ratio"
        )

        if expense_ratio is None:
            raise ValueError(
                "Nincs költséghányad megadva."
            )

        expense_ratio = D(expense_ratio)

        if not 0 <= expense_ratio <= 100:
            raise ValueError(
                "Érvénytelen költséghányad."
            )

        if self.tax_year == 2026:
            if expense_ratio == 40:
                expense_ratio = D(45)

        if self.tax_year >= 2027:
            if expense_ratio in (40, 45):
                expense_ratio = D(50)

        return (
            D(100) - expense_ratio
        ) / D(100)

    def get_taxpayer_status(self):

        pensioner = bool(
            self.profile.get("pensioner", 0)
        )

        employed = bool(
            self.profile.get("insured_elsewhere", 0)
        )

        student = bool(
            self.profile.get("student_full_time", 0)
        )

        main_activity = bool(
            self.profile.get("main_activity", 1)
        )

        if pensioner:
            return "PENSIONER"

        if student:
            return "STUDENT"

        if employed:
            return "SECONDARY"

        if main_activity:
            return "MAIN"

        raise ValueError(
            "Az adózási profilban nincs egyértelmű "
            "biztosítási jogállás."
        )

    def load_payments(self):

        conn = get_connection()

        try:
            rows = conn.execute(
                """
                SELECT
                    p.payment_date,
                    p.amount
                FROM invoice_payments p
                JOIN invoices i
                    ON p.invoice_id = i.id
                WHERE i.taxpayer_id = ?
                  AND p.payment_date >= ?
                  AND p.payment_date < ?
                ORDER BY
                    p.payment_date,
                    p.id
                """,
                (
                    self.taxpayer_id,
                    f"{self.tax_year}-01-01",
                    f"{self.tax_year + 1}-01-01"
                )
            ).fetchall()
        finally:
            conn.close()

        return rows

    def get_monthly_revenues(self):

        result = {
            month: D(0)
            for month in range(1, 13)
        }

        for payment in self.load_payments():

            payment_date = date.fromisoformat(
                payment["payment_date"]
            )

            amount = D(payment["amount"])

            result[payment_date.month] += amount

        return result

    def get_annual_revenue(self):

        return sum(
            self.get_monthly_revenues().values(),
            D(0)
        )

    def get_family_allowance_monthly(self):

        mode = self.profile.get(
            "family_allowance_mode",
            "AUTO"
        )

        if mode == "MANUAL":
            return money(
                self.profile.get(
                    "family_allowance_override",
                    0
                )
            )

        children = int(
            self.profile.get("children_count") or 0
        )

        eligible = int(
            self.profile.get(
                "eligible_children_count"
            ) or 0
        )

        if eligible <= 0:
            return D(0)

        if children < eligible:
            raise ValueError(
                "A kedvezményezett gyermekek száma "
                "nem lehet több az eltartottak számánál."
            )

        if children == 1:
            amount = self.setting(
                "family_allowance_1_child"
            )

        elif children == 2:
            amount = self.setting(
                "family_allowance_2_children"
            )

        else:
            amount = self.setting(
                "family_allowance_3_children"
            )

        return amount * eligible

    def is_allowance_active(
        self,
        flag_name,
        month,
        start_field=None,
        end_field=None
    ):

        if not bool(self.profile.get(flag_name, 0)):
            return False

        month_start = date(
            self.tax_year,
            month,
            1
        )

        if month == 12:
            month_end = date(
                self.tax_year + 1,
                1,
                1
            )
        else:
            month_end = date(
                self.tax_year,
                month + 1,
                1
            )

        if start_field:
            value = self.profile.get(start_field)

            if value:
                start = date.fromisoformat(value)

                if start >= month_end:
                    return False

        if end_field:
            value = self.profile.get(end_field)

            if value:
                end = date.fromisoformat(value)

                if end < month_start:
                    return False

        return True

    def get_monthly_allowances(self, month):

        young = D(0)
        mother = D(0)
        personal = D(0)

        if self.is_allowance_active(
            "young_under_25",
            month,
            "young_under_25_start_date",
            "young_under_25_end_date"
        ):
            young = self.setting(
                "young_under_25_monthly_amount"
            )

        if self.is_allowance_active(
            "mother_under_30",
            month,
            "mother_under_30_start_date",
            "mother_under_30_end_date"
        ):
            mother = self.setting(
                "mother_under_30_monthly_amount"
            )

        if self.is_allowance_active(
            "disabled_benefit",
            month,
            "personal_allowance_start_date",
            "personal_allowance_end_date"
        ):
            personal = self.setting(
                "personal_allowance_monthly_amount"
            )

        return {
            "young": young,
            "mother": mother,
            "personal": personal,
            "family": self.get_family_allowance_monthly()
        }

    def calculate(self):

        if self.profile.get("tax_mode") != "Átalányadózó":
            raise ValueError(
                "Ez a motor kizárólag átalányadózó "
                "egyéni vállalkozókra használható."
            )

        status = self.get_taxpayer_status()

        monthly_revenues = self.get_monthly_revenues()

        income_ratio = self.get_income_ratio()

        exempt_limit = self.setting(
            "annual_exempt_limit"
        )

        tb_rate = self.setting("tb_rate") / D(100)
        social_rate = (
            self.setting("social_rate") / D(100)
        )
        income_tax_rate = (
            self.setting("income_tax_rate") / D(100)
        )
        credit_rate = (
            self.setting("tax_credit_rate") / D(100)
        )

        monthly_results = {}

        cumulative_income = D(0)
        previous_taxable_income = D(0)

        annual_revenue = D(0)
        annual_income = D(0)
        annual_taxable_income = D(0)

        annual_tb_base = D(0)
        annual_social_base = D(0)

        annual_tb_tax = D(0)
        annual_social_tax = D(0)

        annual_gross_income_tax = D(0)
        annual_income_tax = D(0)

        annual_tax_credit = D(0)

        annual_family_allowance = D(0)
        annual_young_allowance = D(0)
        annual_mother_allowance = D(0)
        annual_personal_allowance = D(0)

        annual_family_contribution_relief = D(0)

        minimum_wage = self.setting(
            "minimum_wage"
        )

        tb_minimum = (
            minimum_wage
            * self.setting(
                "tb_minimum_base_multiplier"
            )
        )

        social_minimum = (
            minimum_wage
            * self.setting(
                "social_minimum_base_multiplier"
            )
        )

        # A havi alapokhoz negyedéves göngyölítés.
        # A profil jelenleg nem tartalmaz teljes
        # szünetelési és biztosítási időszakokat.

        for quarter_start in (1, 4, 7, 10):

            quarter_months = range(
                quarter_start,
                quarter_start + 3
            )

            quarter_taxable = D(0)

            quarter_data = {}

            for month in quarter_months:

                revenue = monthly_revenues[month]

                income = revenue * income_ratio

                cumulative_income += income

                taxable_cumulative = max(
                    D(0),
                    cumulative_income - exempt_limit
                )

                taxable_month = max(
                    D(0),
                    taxable_cumulative
                    - previous_taxable_income
                )

                previous_taxable_income = (
                    taxable_cumulative
                )

                quarter_taxable += taxable_month

                quarter_data[month] = {
                    "revenue": revenue,
                    "income": income,
                    "taxable_income": taxable_month
                }

            quarter_average = (
                quarter_taxable / D(3)
            )

            for month in quarter_months:

                data = quarter_data[month]

                revenue = data["revenue"]
                income = data["income"]
                taxable = data["taxable_income"]

                if status == "PENSIONER":
                    tb_base = D(0)
                    social_base = D(0)

                elif status == "MAIN":
                    tb_base = max(
                        quarter_average,
                        tb_minimum
                    )

                    social_base = max(
                        quarter_average,
                        social_minimum
                    )

                else:
                    tb_base = quarter_average
                    social_base = quarter_average

                tb_before_relief = (
                    tb_base * tb_rate
                )

                social_tax = (
                    social_base * social_rate
                )

                allowances = (
                    self.get_monthly_allowances(month)
                )

                gross_income_tax = (
                    taxable * income_tax_rate
                )

                tax_credit = min(
                    gross_income_tax,
                    taxable * credit_rate
                )

                remaining_tax_base = taxable

                mother_base = min(
                    remaining_tax_base,
                    allowances["mother"]
                )
                remaining_tax_base -= mother_base

                young_base = min(
                    remaining_tax_base,
                    allowances["young"]
                )
                remaining_tax_base -= young_base

                personal_base = min(
                    remaining_tax_base,
                    allowances["personal"]
                )
                remaining_tax_base -= personal_base

                family_base = min(
                    remaining_tax_base,
                    allowances["family"]
                )
                remaining_tax_base -= family_base

                income_tax = max(
                    D(0),
                    remaining_tax_base
                    * income_tax_rate
                    - tax_credit
                )

                unused_family_base = max(
                    D(0),
                    allowances["family"] - family_base
                )

                family_contribution_relief = min(
                    tb_before_relief,
                    unused_family_base
                    * income_tax_rate
                )

                tb_tax = max(
                    D(0),
                    tb_before_relief
                    - family_contribution_relief
                )

                total_tax = (
                    tb_tax
                    + social_tax
                    + income_tax
                )

                monthly_results[month] = {
                    "revenue": ft(revenue),
                    "income": ft(income),
                    "taxable_income": ft(taxable),
                    "tb_base": ft(tb_base),
                    "social_base": ft(social_base),
                    "tb_tax": ft(tb_tax),
                    "social_tax": ft(social_tax),
                    "gross_income_tax": ft(
                        gross_income_tax
                    ),
                    "tax_credit": ft(tax_credit),
                    "family_allowance": ft(
                        allowances["family"]
                    ),
                    "young_allowance": ft(
                        allowances["young"]
                    ),
                    "mother_allowance": ft(
                        allowances["mother"]
                    ),
                    "personal_allowance": ft(
                        allowances["personal"]
                    ),
                    "family_contribution_relief": ft(
                        family_contribution_relief
                    ),
                    "income_tax": ft(income_tax),
                    "total_tax": ft(total_tax)
                }

                annual_revenue += revenue
                annual_income += income
                annual_taxable_income += taxable

                annual_tb_base += tb_base
                annual_social_base += social_base

                annual_tb_tax += tb_tax
                annual_social_tax += social_tax

                annual_gross_income_tax += (
                    gross_income_tax
                )

                annual_income_tax += income_tax

                annual_tax_credit += tax_credit

                annual_family_allowance += (
                    allowances["family"]
                )

                annual_young_allowance += (
                    allowances["young"]
                )

                annual_mother_allowance += (
                    allowances["mother"]
                )

                annual_personal_allowance += (
                    allowances["personal"]
                )

                annual_family_contribution_relief += (
                    family_contribution_relief
                )

        total_tax = (
            annual_tb_tax
            + annual_social_tax
            + annual_income_tax
        )

        net_income = (
            annual_revenue - total_tax
        )

        return {
            "taxpayer_id": self.taxpayer_id,
            "taxpayer_name": self.taxpayer["name"],
            "tax_year": self.tax_year,

            "taxpayer_status": status,

            "expense_ratio": ft(
                D(100) - income_ratio * D(100)
            ),

            "vat_mode": self.profile.get(
                "vat_mode",
                ""
            ),

            "children_count": int(
                self.profile.get(
                    "children_count"
                ) or 0
            ),

            "eligible_children_count": int(
                self.profile.get(
                    "eligible_children_count"
                ) or 0
            ),

            "monthly_revenues": {
                month: ft(value)
                for month, value
                in monthly_revenues.items()
            },

            "monthly_results": monthly_results,

            "annual_revenue": ft(
                annual_revenue
            ),

            "income_ratio": float(
                income_ratio
            ),

            "income_base": ft(
                annual_income
            ),

            "exempt_limit": ft(
                exempt_limit
            ),

            "taxable_income": ft(
                annual_taxable_income
            ),

            "tb_base": ft(
                annual_tb_base
            ),

            "social_base": ft(
                annual_social_base
            ),

            "tb_tax": ft(
                annual_tb_tax
            ),

            "social_tax": ft(
                annual_social_tax
            ),

            "gross_income_tax": ft(
                annual_gross_income_tax
            ),

            "tax_credit": ft(
                annual_tax_credit
            ),

            "annual_family_allowance": ft(
                annual_family_allowance
            ),

            "annual_young_under_25_allowance": ft(
                annual_young_allowance
            ),

            "annual_mother_under_30_allowance": ft(
                annual_mother_allowance
            ),

            "annual_personal_allowance": ft(
                annual_personal_allowance
            ),

            "family_contribution_relief": ft(
                annual_family_contribution_relief
            ),

            "income_tax": ft(
                annual_income_tax
            ),

            "total_tax": ft(
                total_tax
            ),

            "net_income": ft(
                net_income
            )
        }
