from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.orm import Session

from database import get_db

from models import TaxYearConfig

from schemas import TaxYearConfigCreate

router = APIRouter(
    prefix="/settings",
    tags=["Settings"]
)


@router.get("/taxyears")
def get_tax_years(
    db: Session = Depends(get_db)
):
    return db.query(
        TaxYearConfig
    ).all()


@router.get("/taxyears/{tax_year}")
def get_tax_year(
    tax_year: int,
    db: Session = Depends(get_db)
):

    return db.query(
        TaxYearConfig
    ).filter(
        TaxYearConfig.tax_year ==
        tax_year
    ).first()


@router.post("/taxyears")
def create_tax_year(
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

    db.refresh(entity)

    return entity


@router.put("/taxyears/{tax_year}")
def update_tax_year(
    tax_year: int,
    data: TaxYearConfigCreate,
    db: Session = Depends(get_db)
):

    row = db.query(
        TaxYearConfig
    ).filter(
        TaxYearConfig.tax_year ==
        tax_year
    ).first()

    if not row:
        return {
            "error": "Tax year not found"
        }

    row.szja_rate = data.szja_rate
    row.tb_rate = data.tb_rate
    row.szocho_rate = data.szocho_rate

    row.minimum_wage = data.minimum_wage

    row.guaranteed_wage = (
        data.guaranteed_wage
    )

    row.tax_free_income_limit = (
        data.tax_free_income_limit
    )

    row.revenue_limit = (
        data.revenue_limit
    )

    db.commit()

    db.refresh(row)

    return row


@router.delete("/taxyears/{tax_year}")
def delete_tax_year(
    tax_year: int,
    db: Session = Depends(get_db)
):

    row = db.query(
        TaxYearConfig
    ).filter(
        TaxYearConfig.tax_year ==
        tax_year
    ).first()

    if not row:
        return {
            "error": "Tax year not found"
        }

    db.delete(row)

    db.commit()

    return {
        "success": True
    }
