from datetime import datetime

from database import get_connection
from partner_matcher import PartnerMatcher


class InvoiceImportService:

    def __init__(self):

        self.partner_matcher = (
            PartnerMatcher()
        )

    def import_invoice(
        self,
        taxpayer_id,
        invoice_number,
        invoice_date,
        completion_date,
        gross_amount,
        partner_name,
        partner_tax_number,
        nav_transaction_id
    ):

        conn = get_connection()

        existing = conn.execute(
            """
            SELECT id
            FROM invoices
            WHERE taxpayer_id = ?
            AND invoice_number = ?
            """,
            (
                taxpayer_id,
                invoice_number
            )
        ).fetchone()

        if existing:

            conn.close()
            return False

        partner_id = (
            self.partner_matcher
            .get_or_create_partner(
                taxpayer_id,
                partner_name,
                partner_tax_number
            )
        )

        conn.execute(
            """
            INSERT INTO invoices
            (
                taxpayer_id,
                partner_id,
                invoice_number,
                invoice_date,
                completion_date,
                gross_amount,
                source_system,
                imported_at,
                nav_transaction_id
            )
            VALUES
            (
                ?,?,?,?,?,?,?,?,?
            )
            """,
            (
                taxpayer_id,
                partner_id,
                invoice_number,
                invoice_date,
                completion_date,
                gross_amount,
                "NAV",
                datetime.now().isoformat(),
                nav_transaction_id
            )
        )

        conn.commit()
        conn.close()

        return True
