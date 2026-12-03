from dataclasses import dataclass


@dataclass
class Taxpayer:
    id: int | None
    tax_number: str
    name: str
    tax_type: str
    start_date: str
    active: bool = True


@dataclass
class TaxSettings:
    id: int | None

    tax_year: int

    exempt_limit: float

    pension_rate: float
    health_rate: float
    social_rate: float
    income_rate: float
