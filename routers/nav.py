from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.orm import Session

from database import get_db

from models import NavCredential

from schemas import (
    NavCredentialCreate
)

from services.nav_service import (
    NAVService
)

router = APIRouter(
    prefix="/nav",
    tags=["NAV"]
)


@router.post("/credentials")
def create_credentials(
    data: NavCredentialCreate,
    db: Session = Depends(get_db)
):

    entity = NavCredential(

        taxpayer_id=
        data.taxpayer_id,

        login_name=
        data.login_name,

        password=
        data.password,

        signature_key=
        data.signature_key,

        exchange_key=
        data.exchange_key
    )

    db.add(entity)

    db.commit()

    db.refresh(entity)

    return entity


@router.get("/test")
def test_connection():

    nav = NAVService()

    return nav.test_connection()


@router.post("/sync")
def sync(
    taxpayer_id: int,
    db: Session = Depends(get_db)
):

    service = NAVService()

    return service.sync(
        db,
        taxpayer_id
    )
