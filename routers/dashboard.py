from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.orm import Session

from database import get_db

from models import (
    Revenue,
    Invoice,
    Taxpayer,
    TaxCalculation
)

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"]
)


@router.get("/")
def dashboard(
    db: Session = Depends(get_db)
):

    revenues = db.query(
        Revenue
    ).all()

    calculations = db.query(
        TaxCalculation
    ).all()

    return {

        "taxpayers":
        db.query(Taxpayer).count(),

        "invoices":
        db.query(Invoice).count(),

        "revenue":
        sum(
            x.amount
            for x in revenues
        ),

        "tb":
        sum(
            x.tb_amount
            for x in calculations
        ),

        "szocho":
        sum(
            x.szocho_amount
            for x in calculations
        ),

        "szja":
        sum(
            x.szja_amount
            for x in calculations
        )
    }
