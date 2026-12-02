from datetime import date

from models import Invoice
from models import Revenue


class NAVService:

    def test_connection(self):

        return {
            "success": True,
            "message": "NAV adapter működik"
        }

    def query_invoices(self):

        return [
            {
                "invoice_number": "NAV-001",
                "gross_amount": 100000,
                "date": date.today()
            }
        ]

    def sync(
        self,
        db,
        taxpayer_id
    ):

        invoices = self.query_invoices()

        imported = 0

        for item in invoices:

            invoice = Invoice(
                invoice_number=item[
                    "invoice_number"
                ],

                partner_id=None,

                issue_date=item["date"],

                fulfillment_date=item[
                    "date"
                ],

                gross_amount=item[
                    "gross_amount"
                ],

                source="NAV"
            )

            db.add(invoice)

            db.flush()

            revenue = Revenue(
                invoice_id=invoice.id,

                revenue_date=item[
                    "date"
                ],

                amount=item[
                    "gross_amount"
                ]
            )

            db.add(revenue)

            imported += 1

        db.commit()

        return {
            "success": True,
            "imported": imported
        }
