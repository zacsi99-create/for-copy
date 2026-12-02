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

@router.get("/dashboard")
def dashboard(
    request: Request,
    db: Session = Depends(get_db)
):

    revenues = db.query(
        Revenue
    ).all()

    calculations = db.query(
        TaxCalculation
    ).all()

    taxpayers = db.query(
        Taxpayer
    ).all()

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,

            "taxpayers": taxpayers,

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
    )
