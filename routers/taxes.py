from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.orm import Session

from database import get_db

from services.tax_service import (
    TaxService
)

router = APIRouter(
    prefix="/taxes",
    tags=["Taxes"]
)


@router.post("/calculate")
def calculate_tax(
    taxpayer_id: int,
    tax_year: int,
    db: Session = Depends(get_db)
):

    result = TaxService.calculate_year(
        db,
        taxpayer_id,
        tax_year
    )

    return result
