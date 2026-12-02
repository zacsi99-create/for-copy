from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.orm import Session

from database import get_db

from models import Invoice

from schemas import InvoiceCreate

router = APIRouter(
    prefix="/invoices",
    tags=["Invoices"]
)


@router.get("/")
def get_invoices(
    db: Session = Depends(get_db)
):
    return db.query(
        Invoice
    ).all()


@router.post("/")
def create_invoice(
    invoice: InvoiceCreate,
    db: Session = Depends(get_db)
):

    entity = Invoice(
        invoice_number=invoice.invoice_number,
        partner_id=invoice.partner_id,
        issue_date=invoice.issue_date,
        fulfillment_date=invoice.fulfillment_date,
        gross_amount=invoice.gross_amount
    )

    db.add(entity)

    db.commit()

    db.refresh(entity)

    return entity
