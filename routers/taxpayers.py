from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.orm import Session

from database import get_db

from models import Taxpayer

from schemas import (
    TaxpayerCreate,
    TaxpayerResponse
)

router = APIRouter(
    prefix="/taxpayers",
    tags=["Taxpayers"]
)


@router.get(
    "/",
    response_model=list[TaxpayerResponse]
)
def get_taxpayers(
    db: Session = Depends(get_db)
):
    return db.query(
        Taxpayer
    ).all()


@router.get("/{taxpayer_id}")
def get_taxpayer(
    taxpayer_id: int,
    db: Session = Depends(get_db)
):
    return db.query(
        Taxpayer
    ).filter(
        Taxpayer.id == taxpayer_id
    ).first()


@router.post("/")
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


@router.delete("/{taxpayer_id}")
def delete_taxpayer(
    taxpayer_id: int,
    db: Session = Depends(get_db)
):

    entity = db.query(
        Taxpayer
    ).filter(
        Taxpayer.id == taxpayer_id
    ).first()

    if entity:
        db.delete(entity)
        db.commit()

    return {
        "success": True
    }
