from xml.etree.ElementTree import Element
from xml.etree.ElementTree import SubElement
from xml.etree.ElementTree import tostring


class Return2658Generator:

    def generate(
            self,
            taxpayer,
            calculation,
            tax_year
    ):

        root = Element("Return2658")

        header = SubElement(root, "Header")

        SubElement(
            header,
            "TaxYear"
        ).text = str(tax_year)

        SubElement(
            header,
            "TaxpayerName"
        ).text = taxpayer.name

        SubElement(
            header,
            "TaxNumber"
        ).text = taxpayer.tax_number or ""

        body = SubElement(
            root,
            "TaxData"
        )

        SubElement(
            body,
            "Revenue"
        ).text = str(calculation.revenue)

        SubElement(
            body,
            "Income"
        ).text = str(calculation.income)

        SubElement(
            body,
            "TaxableIncome"
        ).text = str(
            calculation.taxable_income
        )

        SubElement(
            body,
            "TBAmount"
        ).text = str(
            calculation.tb_amount
        )

        SubElement(
            body,
            "SzochoAmount"
        ).text = str(
            calculation.szocho_amount
        )

        SubElement(
            body,
            "SZJAAmount"
        ).text = str(
            calculation.szja_amount
        )

        return tostring(
            root,
            encoding="utf-8"
        )
