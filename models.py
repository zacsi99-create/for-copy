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
