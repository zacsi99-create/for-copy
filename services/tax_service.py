from sqlalchemy.orm import Session

from models import (
    Revenue,
    Taxpayer,
    TaxYearConfig,
    TaxCalculation
)

from services.tax_engine import (
    calculate_tax
)


class TaxService:

    @staticmethod
    def calculate_year(
        db: Session,
        taxpayer_id: int,
        tax_year: int
    ):

        taxpayer = db.query(
            Taxpayer
        ).filter(
            Taxpayer.id == taxpayer_id
        ).first()

        if not taxpayer:
            raise Exception(
                "Taxpayer not found"
            )

        config = db.query(
            TaxYearConfig
        ).filter(
            TaxYearConfig.tax_year ==
            tax_year
        ).first()

        if not config:
            raise Exception(
                "Tax year not configured"
            )

        revenues = db.query(
            Revenue
        ).all()

        total_revenue = sum(
            r.amount
            for r in revenues
            if r.revenue_date.year == tax_year
        )

        result = calculate_tax(
            total_revenue,
            taxpayer.cost_rate,
            config
        )

        calculation = TaxCalculation(
            taxpayer_id=taxpayer_id,
            tax_year=tax_year,
            revenue=total_revenue,
            income=result["income"],
            taxable_income=result[
                "taxable_income"
            ],
            tb_amount=result["tb"],
            szocho_amount=result[
                "szocho"
            ],
            szja_amount=result[
                "szja"
            ]
        )

        db.add(calculation)

        db.commit()

        db.refresh(calculation)

        return calculation
