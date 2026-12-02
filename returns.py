from pathlib import Path

from models import Taxpayer
from models import TaxCalculation

from xml_generator import (
    Return2658Generator
)


class ReturnService:

    def __init__(self):
        self.generator = (
            Return2658Generator()
        )

    def build_xml(
            self,
            db,
            taxpayer_id,
            tax_year
    ):

        taxpayer = db.query(
            Taxpayer
        ).filter(
            Taxpayer.id ==
            taxpayer_id
        ).first()

        calculation = db.query(
            TaxCalculation
        ).filter(
            TaxCalculation.taxpayer_id ==
            taxpayer_id,

            TaxCalculation.tax_year ==
            tax_year

        ).first()

        if not taxpayer:
            raise Exception(
                "Taxpayer not found"
            )

        if not calculation:
            raise Exception(
                "Calculation not found"
            )

        xml_data = (
            self.generator.generate(
                taxpayer,
                calculation,
                tax_year
            )
        )

        output_folder = Path("exports")

        output_folder.mkdir(
            exist_ok=True
        )

        file_name = (
            f"2658_"
            f"{taxpayer_id}_"
            f"{tax_year}.xml"
        )

        file_path = (
            output_folder /
            file_name
        )

        file_path.write_bytes(
            xml_data
        )

        return str(file_path)
