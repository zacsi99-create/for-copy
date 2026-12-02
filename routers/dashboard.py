from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.orm import Session

from database import get_db

from models import Revenue
from models import TaxCalculation
from models import Invoice
from models import Taxpayer

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"]
)


@router.get("/")
def get_dashboard(
    db: Session = Depends(get_db)
):
    revenues = db.query(
        Revenue
    ).all()

    calculations = db.query(
        TaxCalculation
    ).all()

    invoice_count = db.query(
        Invoice
    ).count()

    taxpayer_count = db.query(
        Taxpayer
    ).count()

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

    total_szja = sum(
        x.szja_amount
        for x in calculations
    )

    return {
        "taxpayer_count": taxpayer_count,
        "invoice_count": invoice_count,
        "total_revenue": total_revenue,
        "total_tb": total_tb,
        "total_szocho": total_szocho,
        "total_szja": total_szja,
        "calculation_count": len(
            calculations
        )
    }


@router.get("/kpi")
def get_kpi(
    db: Session = Depends(get_db)
):
    revenues = db.query(
        Revenue
    ).all()

    calculations = db.query(
        TaxCalculation
    ).all()

    return {
        "revenue": sum(
            x.amount
            for x in revenues
        ),

        "tb": sum(
            x.tb_amount
            for x in calculations
        ),

        "szocho": sum(
            x.szocho_amount
            for x in calculations
        ),

        "szja": sum(
            x.szja_amount
            for x in calculations
        )
    }
