from dataclasses import dataclass


@dataclass
class Taxpayer:

    id: int | None

    tax_number: str
    name: str

    start_date: str

    active: bool

    activity_name: str
    activity_code: str

    tax_mode: str

    expense_ratio: int

    vat_mode: str

    pensioner: bool

    insured_elsewhere: bool

    suspended: bool

    suspended_from: str
    suspended_to: str

    notes: str


@dataclass
class TaxSettings:

    id: int | None

    tax_year: int

    exempt_limit: float

    pension_rate: float
    health_rate: float
    social_rate: float
    income_rate: float


@dataclass
class MonthlyRevenue:

    id: int | None

    taxpayer_id: int

    tax_year: int
    tax_month: int

    revenue: float
