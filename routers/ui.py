from fastapi import APIRouter
from fastapi import Depends
from fastapi import Request

from fastapi.templating import (
    Jinja2Templates
)

from sqlalchemy.orm import Session

from database import get_db

from models import (
    Revenue,
    Taxpayer,
    TaxYearConfig,
    TaxCalculation
)

router = APIRouter(
    prefix="/ui",
    tags=["UI"]
)

templates = Jinja2Templates(
    directory="templates"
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

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,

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


@router.get("/taxpayers")
def taxpayers(
    request: Request,
    db: Session = Depends(get_db)
):

    rows = db.query(
        Taxpayer
    ).all()

    return templates.TemplateResponse(
        "taxpayers.html",
        {
            "request": request,
            "taxpayers": rows
        }
    )


@router.get("/settings")
def settings(
    request: Request,
    db: Session = Depends(get_db)
):

    rows = db.query(
        TaxYearConfig
    ).all()

    return templates.TemplateResponse(
        "settings.html",
        {
            "request": request,
            "years": rows
        }
    )
