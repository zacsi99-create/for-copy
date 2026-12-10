from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from database import get_connection
from insurance_periods import InsurancePeriods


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


class TaxEngine:

    def __init__(self, taxpayer_id, tax_year):

        self.taxpayer_id = int(taxpayer_id)
        self.tax_year = int(tax_year)

        self.taxpayer = self.load_taxpayer()
        self.profile = self.load_profile()
        self.settings = self.load_settings()

        self.insurance = InsurancePeriods(
            self.taxpayer_id,
            self.tax_year
        )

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
            if self.setting(name) < 0:
                raise ValueError(
                    f"Negatív adóparaméter: {name}"
                )

        if self.setting("minimum_wage") <= 0:
            raise ValueError(
                "A minimálbér nem lehet nulla."
            )

        if self.tax_year >= 2026:
            if self.setting(
                "social_minimum_base_multiplier"
            ) != D(1):
                raise ValueError(
                    "2026-tól a szocho minimumalap "
                    "szorzója 1,0."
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

        if self.tax_year == 2026:
            if expense_ratio == 40:
                expense_ratio = D(45)

        if self.tax_year >= 2027:
            if expense_ratio in (40, 45):
                expense_ratio = D(50)

        if not 0 <= expense_ratio <= 100:
            raise ValueError(
                "Érvénytelen költséghányad."
            )

        return (
            D(100) - expense_ratio
        ) / D(100)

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
                ORDER BY p.payment_date, p.id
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

        revenues = {
            month: D(0)
            for month in range(1, 13)
        }

        for payment in self.load_payments():

            payment_date = date.fromisoformat(
                payment["payment_date"]
            )

            revenues[payment_date.month] += D(
                payment["amount"]
            )

        return revenues

    def get_annual_revenue(self):

        return sum(
            self.get_monthly_revenues().values(),
            D(0)
        )

    def get_insurance_details(self):

        validation = self.insurance.validate_year()

        if not validation["valid"]:
            raise ValueError(
                "Hiányzó biztosítási időszakok: "
                + ", ".join(
                    str(month)
                    for month in validation[
                        "missing_months"
                    ]
                )
            )

        return validation["monthly_details"]

    def get_month_status(self, details):

        status_fields = {
            "MAIN": "main_days",
            "SECONDARY": "secondary_days",
            "STUDENT": "student_days",
            "PENSIONER": "pensioner_days",
            "SUSPENDED": "suspended_days"
        }

        active = [
            status
            for status, field in status_fields.items()
            if details[field] > 0
        ]

        if len(active) != 1:
            raise ValueError(
                f"A(z) {details['month']}. hónapban "
                "többféle jogviszony szerepel. "
                "Ehhez napi bontású járulékszámítás "
                "szükséges."
            )

        return active[0]

    def get_family_allowance_monthly(self):

        mode = self.profile.get(
            "family_allowance_mode",
            "AUTO"
        )

        if mode == "MANUAL":
            return max(
                D(0),
                D(self.profile.get(
                    "family_allowance_override"
                ))
            )

        children = int(
            self.profile.get(
                "children_count"
            ) or 0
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
                "nem lehet nagyobb az eltartottak "
                "számánál."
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

    def allowance_active(
        self,
        flag,
        month,
        start_field=None,
        end_field=None
    ):

        if not self.profile.get(flag, 0):
            return False

        month_start = date(
            self.tax_year,
            month,
            1
        )

        if month == 12:
            next_month = date(
                self.tax_year + 1,
                1,
                1
            )
        else:
            next_month = date(
                self.tax_year,
                month + 1,
                1
            )

        if start_field:
            value = self.profile.get(start_field)

            if value:
                if date.fromisoformat(value) >= next_month:
                    return False

        if end_field:
            value = self.profile.get(end_field)

            if value:
                if date.fromisoformat(value) < month_start:
                    return False

        return True

    def get_monthly_allowances(self, month):

        young = D(0)
        mother = D(0)
        personal = D(0)

        if self.allowance_active(
            "young_under_25",
            month,
            "young_under_25_start_date",
            "young_under_25_end_date"
        ):
            young = self.setting(
                "young_under_25_monthly_amount"
            )

        if self.allowance_active(
            "mother_under_30",
            month,
            "mother_under_30_start_date",
            "mother_under_30_end_date"
        ):
            mother = self.setting(
                "mother_under_30_monthly_amount"
            )

        if self.allowance_active(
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

    def get_minimum_wage_base(self):

        use_guaranteed = bool(
            self.profile.get(
                "guaranteed_wage_required",
                0
            )
        )

        if use_guaranteed:
            return self.setting("guaranteed_wage")

        return self.setting("minimum_wage")

    def calculate(self):

        if self.profile.get(
            "tax_mode"
        ) != "Átalányadózó":
            raise ValueError(
                "A motor kizárólag átalányadózókra "
                "használható."
            )

        insurance_details = (
            self.get_insurance_details()
        )

        monthly_revenues = (
            self.get_monthly_revenues()
        )

        income_ratio = self.get_income_ratio()

        exempt_limit = self.setting(
            "annual_exempt_limit"
        )

        tb_rate = (
            self.setting("tb_rate") / D(100)
        )

        social_rate = (
            self.setting("social_rate") / D(100)
        )

        income_tax_rate = (
            self.setting("income_tax_rate") / D(100)
        )

        credit_rate = (
            self.setting("tax_credit_rate") / D(100)
        )

        minimum_wage_base = (
            self.get_minimum_wage_base()
        )

        minimum_tb_base = (
            minimum_wage_base
            * self.setting(
                "tb_minimum_base_multiplier"
            )
        )

        minimum_social_base = (
            minimum_wage_base
            * self.setting(
                "social_minimum_base_multiplier"
            )
        )

        monthly_results = {}

        cumulative_income = D(0)
        previous_taxable = D(0)

        totals = {
            "annual_revenue": D(0),
            "income_base": D(0),
            "taxable_income": D(0),
            "tb_base": D(0),
            "social_base": D(0),
            "tb_tax": D(0),
            "social_tax": D(0),
            "gross_income_tax": D(0),
            "tax_credit": D(0),
            "annual_family_allowance": D(0),
            "annual_young_under_25_allowance": D(0),
            "annual_mother_under_30_allowance": D(0),
            "annual_personal_allowance": D(0),
            "family_contribution_relief": D(0),
            "income_tax": D(0),
            "total_tax": D(0)
        }

        # A negyedéves göngyölítés előkészítése.
        # A havi járulékalap nem azonos
        # automatikusan a havi SZJA-alappal.

        for quarter_start in (1, 4, 7, 10):

            quarter_months = list(
                range(
                    quarter_start,
                    quarter_start + 3
                )
            )

            quarter_data = {}
            quarter_taxable = D(0)

            for month in quarter_months:

                revenue = monthly_revenues[month]
                income = revenue * income_ratio

                cumulative_income += income

                cumulative_taxable = max(
                    D(0),
                    cumulative_income - exempt_limit
                )

                taxable = max(
                    D(0),
                    cumulative_taxable - previous_taxable
                )

                previous_taxable = cumulative_taxable

                quarter_taxable += taxable

                quarter_data[month] = {
                    "revenue": revenue,
                    "income": income,
                    "taxable": taxable
                }

            quarter_average = (
                quarter_taxable / D(3)
            )

            for month in quarter_months:

                data = quarter_data[month]

                revenue = data["revenue"]
                income = data["income"]
                taxable = data["taxable"]

                details = insurance_details[month]

                status = self.get_month_status(
                    details
                )

                if status == "SUSPENDED":

                    if revenue > 0:
                        raise ValueError(
                            f"A(z) {month}. hónapban "
                            "szünetelés alatt bevétel "
                            "szerepel. Egyedi ellenőrzés "
                            "szükséges."
                        )

                    tb_base = D(0)
                    social_base = D(0)

                elif status == "PENSIONER":

                    tb_base = D(0)
                    social_base = D(0)

                elif status == "MAIN":

                    tb_base = max(
                        quarter_average,
                        minimum_tb_base
                    )

                    social_base = max(
                        quarter_average,
                        minimum_social_base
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

                remaining_base = taxable

                mother_base = min(
                    remaining_base,
                    allowances["mother"]
                )
                remaining_base -= mother_base

                young_base = min(
                    remaining_base,
                    allowances["young"]
                )
                remaining_base -= young_base

                personal_base = min(
                    remaining_base,
                    allowances["personal"]
                )
                remaining_base -= personal_base

                family_base = min(
                    remaining_base,
                    allowances["family"]
                )
                remaining_base -= family_base

                tax_credit = min(
                    remaining_base * income_tax_rate,
                    taxable * credit_rate
                )

                income_tax = max(
                    D(0),
                    remaining_base * income_tax_rate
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
                    "status": status,
                    "insurance_days": details,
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

                additions = {
                    "annual_revenue": revenue,
                    "income_base": income,
                    "taxable_income": taxable,
                    "tb_base": tb_base,
                    "social_base": social_base,
                    "tb_tax": tb_tax,
                    "social_tax": social_tax,
                    "gross_income_tax": gross_income_tax,
                    "tax_credit": tax_credit,
                    "annual_family_allowance":
                        allowances["family"],
                    "annual_young_under_25_allowance":
                        allowances["young"],
                    "annual_mother_under_30_allowance":
                        allowances["mother"],
                    "annual_personal_allowance":
                        allowances["personal"],
                    "family_contribution_relief":
                        family_contribution_relief,
                    "income_tax": income_tax,
                    "total_tax": total_tax
                }

                for key, value in additions.items():
                    totals[key] += value

        net_income = (
            totals["annual_revenue"]
            - totals["total_tax"]
        )

        result = {
            "taxpayer_id": self.taxpayer_id,
            "taxpayer_name": self.taxpayer["name"],
            "tax_year": self.tax_year,

            "expense_ratio": ft(
                D(100) - income_ratio * D(100)
            ),

            "income_ratio": float(income_ratio),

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

            "exempt_limit": ft(exempt_limit),

            "monthly_revenues": {
                month: ft(value)
                for month, value
                in monthly_revenues.items()
            },

            "monthly_results": monthly_results,

            "insurance_details": insurance_details,

            "net_income": ft(net_income)
        }

        for key, value in totals.items():
            result[key] = ft(value)

        return result
