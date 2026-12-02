from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.orm import Session

from database import get_db

from models import Partner

from schemas import PartnerCreate

router = APIRouter(
    prefix="/partners",
    tags=["Partners"]
)


@router.get("/")
def get_partners(
    db: Session = Depends(get_db)
):
    return db.query(
        Partner
    ).all()


@router.post("/")
def create_partner(
    partner: PartnerCreate,
    db: Session = Depends(get_db)
):

    entity = Partner(
        name=partner.name,
        tax_number=partner.tax_number,
        email=partner.email,
        phone=partner.phone
    )

    db.add(entity)

    db.commit()

    db.refresh(entity)

    return entity
