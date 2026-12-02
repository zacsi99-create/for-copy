from fastapi import APIRouter
from fastapi import Depends
from fastapi import Request

from fastapi.templating import (
    Jinja2Templates
)

from sqlalchemy.orm import Session

from database import get_db

from models import (
    Revenue,
    Taxpayer,
    TaxYearConfig,
    TaxCalculation
from fastapi import Form
from fastapi.responses import RedirectResponse

from models import Taxpayer
)

router = APIRouter(
    prefix="/ui",
    tags=["UI"]
)

templates = Jinja2Templates(
    directory="templates"
)


@router.get("/dashboard")
def dashboard(
    request: Request,
    db: Session = Depends(get_db)
):

    revenues = db.query(
        Revenue
    ).all()

    calculations = db.query(
        TaxCalculation
    ).all()

    taxpayers = db.query(
        Taxpayer
    ).all()

    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,

            "taxpayers": taxpayers,

            "revenue": sum(
                x.amount
                for x in revenues
            ),

            "tb": sum(
                x.tb_amount
                for x in calculations
            ),

            "szocho": sum(
                x.szocho_amount
                for x in calculations
            ),

            "szja": sum(
                x.szja_amount
                for x in calculations
            )
        }
    )

@router.get("/taxpayers")
def taxpayers(
    request: Request,
    db: Session = Depends(get_db)
):

    rows = db.query(
        Taxpayer
    ).all()

    return templates.TemplateResponse(
        "taxpayers.html",
        {
            "request": request,
            "taxpayers": rows
        }
    )


@router.get("/settings")
def settings(
    request: Request,
    db: Session = Depends(get_db)
):

    rows = db.query(
        TaxYearConfig
    ).all()

    return templates.TemplateResponse(
        "settings.html",
        {
            "request": request,
            "years": rows
        }
    )
@router.get("/taxpayers/new")
def taxpayer_new(
    request: Request
):

    return templates.TemplateResponse(
        "taxpayer_form.html",
        {
            "request": request
        }
    )


@router.post("/taxpayers/new")
def taxpayer_create(

    request: Request,

    name: str = Form(...),

    tax_number: str = Form(""),

    tax_identifier: str = Form(""),

    taj_number: str = Form(""),

    cost_rate: int = Form(...),

    db: Session = Depends(get_db)

):

    taxpayer = Taxpayer(
        name=name,

        tax_number=tax_number,

        tax_identifier=tax_identifier,

        taj_number=taj_number,

        cost_rate=cost_rate
    )

    db.add(taxpayer)

    db.commit()

    return RedirectResponse(
        url="/ui/taxpayers",
        status_code=302
    )
@router.get("/settings/new")
def settings_new(
    request: Request
):

    return templates.TemplateResponse(
        "taxyear_form.html",
        {
            "request": request
        }
    )


@router.post("/settings/new")
def settings_create(

    tax_year: int = Form(...),

    tb_rate: float = Form(...),

    szocho_rate: float = Form(...),

    szja_rate: float = Form(...),

    minimum_wage: float = Form(...),

    guaranteed_wage: float = Form(...),

    tax_free_income_limit: float = Form(...),

    revenue_limit: float = Form(...),

    db: Session = Depends(get_db)

):

    row = TaxYearConfig(

        tax_year=tax_year,

        tb_rate=tb_rate,

        szocho_rate=szocho_rate,

        szja_rate=szja_rate,

        minimum_wage=minimum_wage,

        guaranteed_wage=guaranteed_wage,

        tax_free_income_limit=
        tax_free_income_limit,

        revenue_limit=revenue_limit
    )

    db.add(row)

    db.commit()

    return RedirectResponse(
        "/ui/settings",
        status_code=302
    )
from fastapi import Form
from fastapi.responses import RedirectResponse

from services.tax_service import (
    TaxService
)

from services.nav_service import (
    NAVService
)

from services.return_service import (
    ReturnService
)
@router.post("/nav-sync")
def nav_sync(

    taxpayer_id: int = Form(...),

    db: Session = Depends(get_db)

):

    service = NAVService()

    service.sync(
        db,
        taxpayer_id
    )

    return RedirectResponse(
        "/ui/dashboard",
        status_code=302
    )


@router.post("/calculate-tax")
def calculate_tax(

    taxpayer_id: int = Form(...),

    tax_year: int = Form(...),

    db: Session = Depends(get_db)

):

    TaxService.calculate_year(
        db,
        taxpayer_id,
        tax_year
    )

    return RedirectResponse(
        "/ui/dashboard",
        status_code=302
    )


@router.post("/generate-xml")
def generate_xml(

    taxpayer_id: int = Form(...),

    tax_year: int = Form(...),

    db: Session = Depends(get_db)

):

    service = ReturnService()

    service.build_xml(
        db,
        taxpayer_id,
        tax_year
    )

    return RedirectResponse(
        "/ui/dashboard",
        status_code=302
    )
from fastapi import Form
from fastapi.responses import RedirectResponse

from services.tax_service import (
    TaxService
)

from services.nav_service import (
    NAVService
)

from services.return_service import (
    ReturnService
)
@router.post("/nav-sync")
def nav_sync(

    taxpayer_id: int = Form(...),

    db: Session = Depends(get_db)

):

    service = NAVService()

    service.sync(
        db,
        taxpayer_id
    )

    return RedirectResponse(
        "/ui/dashboard",
        status_code=302
    )


@router.post("/calculate-tax")
def calculate_tax(

    taxpayer_id: int = Form(...),

    tax_year: int = Form(...),

    db: Session = Depends(get_db)

):

    TaxService.calculate_year(
        db,
        taxpayer_id,
        tax_year
    )

    return RedirectResponse(
        "/ui/dashboard",
        status_code=302
    )


@router.post("/generate-xml")
def generate_xml(

    taxpayer_id: int = Form(...),

    tax_year: int = Form(...),

    db: Session = Depends(get_db)

):

    service = ReturnService()

    service.build_xml(
        db,
        taxpayer_id,
        tax_year
    )

    return RedirectResponse(
        "/ui/dashboard",
        status_code=302
    )
