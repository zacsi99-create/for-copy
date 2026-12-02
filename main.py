from fastapi import FastAPI

from database import Base
from database import engine

from routers import dashboard
from routers import taxpayers
from routers import partners
from routers import invoices
from routers import revenues
from routers import settings
from routers import taxes
from routers import returns
from routers import nav
from routers import nav
from routers import ui

Base.metadata.create_all(
    bind=engine
)

app = FastAPI(
    title="Átalányadó Pro",
    version="0.1.0"
)

app.include_router(
    dashboard.router
)

app.include_router(
    nav.router
)

app.include_router(
    taxpayers.router
)

app.include_router(
    partners.router
)

app.include_router(
    invoices.router
)

app.include_router(
    revenues.router
)

app.include_router(
    settings.router
)

app.include_router(
    taxes.router
)

app.include_router(
    returns.router
)

app.include_router(
    nav.router
)

app.include_router(
    ui.router
)

@app.get("/")
def root():
    return {
        "application": "Átalányadó Pro",
        "version": "0.1.0",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "ok"
    }
