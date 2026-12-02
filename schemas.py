from pydantic import BaseModel


class TaxpayerCreate(BaseModel):
    name: str
    tax_number: str | None = None
    tax_identifier: str | None = None
    taj_number: str | None = None
    cost_rate: int


class TaxpayerResponse(BaseModel):
    id: int
    name: str
    tax_number: str | None = None
    cost_rate: int

    class Config:
        from_attributes = True


class TaxYearConfigCreate(BaseModel):
    tax_year: int

    szja_rate: float
    tb_rate: float
    szocho_rate: float

    minimum_wage: float
    guaranteed_wage: float

    tax_free_income_limit: float

    revenue_limit: float

class PartnerCreate(BaseModel):
    name: str

    tax_number: str | None = None

    email: str | None = None

    phone: str | None = None
