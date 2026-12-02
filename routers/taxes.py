from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.orm import Session

from database import get_db

from models import (
    TaxCalculation,
    Taxpayer,
    Revenue,
    TaxYearConfig
)

from services.tax_engine import (
    calculate_tax
)

router = APIRouter(
    prefix="/taxes",
    tags=["Taxes"]
)


@router.get("/")
def get_tax_calculations(
    db: Session = Depends(get_db)
):
    return db.query(
        TaxCalculation
    ).all()
