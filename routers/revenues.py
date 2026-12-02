from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.orm import Session

from database import get_db

from models import Revenue

from schemas import RevenueCreate

router = APIRouter(
    prefix="/revenues",
    tags=["Revenues"]
)


@router.get("/")
def get_revenues(
    db: Session = Depends(get_db)
):
    return db.query(
        Revenue
    ).all()


@router.post("/")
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


@router.get("/summary/{year}")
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
