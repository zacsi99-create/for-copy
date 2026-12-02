from fastapi import APIRouter
from fastapi import Depends
from sqlalchemy.orm import Session

from database import get_db

from services.return_service import (
    ReturnService
)

router = APIRouter(
    prefix="/returns",
    tags=["Returns"]
)


@router.post("/2658")
def generate_xml(
    taxpayer_id: int,
    tax_year: int,
    db: Session = Depends(get_db)
):

    service = ReturnService()

    file_path = service.build_xml(
        db,
        taxpayer_id,
        tax_year
    )

    return {
        "success": True,
        "file": file_path
    }
