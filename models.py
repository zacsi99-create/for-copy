from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Float
from sqlalchemy import Date
from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship

from database import Base


class Taxpayer(Base):
    __tablename__ = "taxpayers"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String(255), nullable=False)

    tax_number = Column(String(30))

    tax_identifier = Column(String(30))

    taj_number = Column(String(30))

    cost_rate = Column(Integer)

    taxpayer_status = Column(String(50))

    start_date = Column(Date)


class TaxYearConfig(Base):
    __tablename__ = "tax_year_config"

    tax_year = Column(Integer, primary_key=True)

    szja_rate = Column(Float)

    tb_rate = Column(Float)

    szocho_rate = Column(Float)

    minimum_wage = Column(Float)

    guaranteed_wage = Column(Float)

    tax_free_income_limit = Column(Float)

    revenue_limit = Column(Float)

class Partner(Base):
    __tablename__ = "partners"

    id = Column(Integer, primary_key=True)

    name = Column(String(255), nullable=False)

    tax_number = Column(String(30))

    email = Column(String(255))

    phone = Column(String(50))

class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True)

    invoice_number = Column(
        String(100),
        unique=True
    )

    partner_id = Column(
        Integer,
        ForeignKey("partners.id")
    )

    issue_date = Column(Date)

    fulfillment_date = Column(Date)

    gross_amount = Column(Float)

    source = Column(
        String(50),
        default="MANUAL"
    )

    partner = relationship("Partner")

class Revenue(Base):
    __tablename__ = "revenues"

    id = Column(Integer, primary_key=True)

    invoice_id = Column(
        Integer,
        ForeignKey("invoices.id")
    )

    revenue_date = Column(Date)

    amount = Column(Float)

    invoice = relationship(
        "Invoice"
    )
from sqlalchemy import DateTime
from datetime import datetime

class TaxCalculation(Base):
    __tablename__ = "tax_calculations"

    id = Column(Integer, primary_key=True)

    taxpayer_id = Column(Integer)

    tax_year = Column(Integer)

    revenue = Column(Float)

    income = Column(Float)

    taxable_income = Column(Float)

    tb_amount = Column(Float)

    szocho_amount = Column(Float)

    szja_amount = Column(Float)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )
from sqlalchemy import ForeignKey
class NavCredential(Base):
    __tablename__ = "nav_credentials"

    id = Column(
        Integer,
        primary_key=True
    )

    taxpayer_id = Column(
        Integer,
        ForeignKey("taxpayers.id")
    )

    login_name = Column(
        String(100)
    )

    password = Column(
        String(255)
    )

    signature_key = Column(
        String(255)
    )

    exchange_key = Column(
        String(255)
    )
