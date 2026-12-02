from fastapi import FastAPI
from fastapi import Depends
from sqlalchemy.orm import Session

from database import Base
from database import engine
from database import get_db

from models import Taxpayer
from models import TaxYearConfig

from schemas import TaxpayerCreate
from schemas import TaxpayerResponse
from schemas import TaxYearConfigCreate

from fastapi.responses import FileResponse

from returns import ReturnService

from tax_engine import calculate_tax

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Átalányadó Pro"
)


@app.get("/")
def root():
    return {"status": "ok"}


@app.post("/taxpayers")
def create_taxpayer(
        taxpayer: TaxpayerCreate,
        db: Session = Depends(get_db)
):

    entity = Taxpayer(
        name=taxpayer.name,
        tax_number=taxpayer.tax_number,
        tax_identifier=taxpayer.tax_identifier,
        taj_number=taxpayer.taj_number,
        cost_rate=taxpayer.cost_rate
    )

    db.add(entity)

    db.commit()

    db.refresh(entity)

    return entity


@app.get(
    "/taxpayers",
    response_model=list[TaxpayerResponse]
)
def get_taxpayers(
        db: Session = Depends(get_db)
):
    return db.query(Taxpayer).all()


@app.post("/settings/taxyear")
def create_year_config(
        data: TaxYearConfigCreate,
        db: Session = Depends(get_db)
):

    entity = TaxYearConfig(
        tax_year=data.tax_year,
        szja_rate=data.szja_rate,
        tb_rate=data.tb_rate,
        szocho_rate=data.szocho_rate,
        minimum_wage=data.minimum_wage,
        guaranteed_wage=data.guaranteed_wage,
        tax_free_income_limit=data.tax_free_income_limit,
        revenue_limit=data.revenue_limit
    )

    db.add(entity)

    db.commit()

    return {"saved": True}


@app.get("/tax/calculate")
def tax_calculation(

        revenue: float,

        cost_rate: int,

        tax_year: int,

        db: Session = Depends(get_db)
):

    config = db.query(
        TaxYearConfig
    ).filter(
        TaxYearConfig.tax_year == tax_year
    ).first()

    if not config:
        return {
            "error": "TaxYearConfig not found"
        }

    return calculate_tax(
        revenue,
        cost_rate,
        config
    )

@app.post("/partners")
def create_partner(
    partner: PartnerCreate,
    db: Session = Depends(get_db)
):

    entity = Partner(**partner.dict())

    db.add(entity)

    db.commit()

    db.refresh(entity)

    return entity

@app.get("/partners")
def get_partners(
    db: Session = Depends(get_db)
):
    return db.query(
        Partner
    ).all()

@app.post("/invoices")
def create_invoice(
    invoice: InvoiceCreate,
    db: Session = Depends(get_db)
):

    entity = Invoice(**invoice.dict())

    db.add(entity)

    db.commit()

    db.refresh(entity)

    return entity

@app.get("/invoices")
def get_invoices(
    db: Session = Depends(get_db)
):
    return db.query(
        Invoice
    ).all()

@app.post("/revenues")
def create_revenue(
    revenue: RevenueCreate,
    db: Session = Depends(get_db)
):

    entity = Revenue(
        invoice_id=revenue.invoice_id,
        revenue_date=revenue.revenue_date,
        amount=revenue.amount
    )

    db.add(entity)

    db.commit()

    db.refresh(entity)

    return entity

@app.get("/revenues")
def get_revenues(
    db: Session = Depends(get_db)
):
    return db.query(
        Revenue
    ).all()

@app.get("/revenues/summary")
def revenue_summary(
    year: int,
    db: Session = Depends(get_db)
):

    rows = db.query(
        Revenue
    ).all()

    total = sum(
        x.amount
        for x in rows
        if x.revenue_date.year == year
    )

    return {
        "year": year,
        "revenue": total
    }
@app.post(
    "/taxpayer/{taxpayer_id}/calculate"
)
def calculate_taxpayer(
    taxpayer_id: int,
    tax_year: int,
    db: Session = Depends(get_db)
):
    taxpayer = db.query(
    Taxpayer
).get(
    taxpayer_id
)
    config = db.query(
    TaxYearConfig
).filter(
    TaxYearConfig.tax_year ==
    tax_year
).first()
    revenues = db.query(
    Revenue
).all()

year_revenue = sum(
    x.amount
    for x in revenues
    if x.revenue_date.year ==
    tax_year
)result = calculate_tax(
    year_revenue,
    taxpayer.cost_rate,
    config
)entity = TaxCalculation(
    taxpayer_id=taxpayer.id,

    tax_year=tax_year,

    revenue=year_revenue,

    income=result["income"],

    taxable_income=result[
        "taxable_income"
    ],

    tb_amount=result["tb"],

    szocho_amount=result["szocho"],

    szja_amount=result["szja"]
)db.add(entity)

db.commit()
@app.get(
    "/tax-calculations"
)
def tax_calculations(
    db: Session = Depends(get_db)
):
    return db.query(
        TaxCalculation
    ).all()@app.get(
    "/dashboard"
)
def dashboard(
    db: Session = Depends(get_db)
):
    revenues = db.query(
    Revenue
).all()

calculations = db.query(
    TaxCalculation
).all()
total_revenue = sum(
    x.amount
    for x in revenues
)
total_tb = sum(
    x.tb_amount
    for x in calculations
)
total_szocho = sum(
    x.szocho_amount
    for x in calculations
)
return {

    "revenue": total_revenue,

    "tb": total_tb,

    "szocho": total_szocho,

    "calculations":
    len(calculations)
}
@app.post(
    "/returns/2658"
)
def generate_return(
        taxpayer_id: int,
        tax_year: int,
        db: Session = Depends(get_db)
):

    service = ReturnService()

    file_path = service.build_xml(
        db,
        taxpayer_id,
        tax_year
    )

    return {
        "success": True,
        "file": file_path
    }


@app.get(
    "/returns/download"
)
def download_return(
        taxpayer_id: int,
        tax_year: int
):

    file_name = (
        f"exports/2658_"
        f"{taxpayer_id}_"
        f"{tax_year}.xml"
    )

    return FileResponse(
        file_name,
        media_type="application/xml"
    )
