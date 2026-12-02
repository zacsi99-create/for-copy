from fastapi import APIRouter

from services.nav_service import (
    NAVService
)

router = APIRouter(
    prefix="/nav",
    tags=["NAV"]
)


@router.get("/test")
def test_connection():

    nav = NAVService()

    return nav.test_connection(
        "",
        "",
        "",
        ""
    )
