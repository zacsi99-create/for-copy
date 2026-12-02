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

class InvoiceCreate(BaseModel):

    invoice_number: str

    partner_id: int

    issue_date: date

    fulfillment_date: date

    gross_amount: float

class RevenueCreate(BaseModel):

    invoice_id: int

    revenue_date: date

    amount: float
class TaxCalculationResponse(BaseModel):

    revenue: float

    income: float

    taxable_income: float

    tb_amount: float

    szocho_amount: float

    szja_amount: float

    class Config:
        from_attributes = True
class NavCredentialCreate(BaseModel):
    taxpayer_id: int

    login_name: str

    password: str

    signature_key: str

    exchange_key: str
