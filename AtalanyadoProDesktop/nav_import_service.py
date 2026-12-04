from database import get_connection


class InvoiceImportService:

    def import_invoice(
        self,
        taxpayer_id,
        invoice_number,
        invoice_date,
        completion_date,
        gross_amount,
        partner_name,
        nav_transaction_id
    ):

        conn = get_connection()

        existing = conn.execute(
            """
            SELECT id
            FROM invoices
            WHERE invoice_number = ?
            AND taxpayer_id = ?
            """,
            (
                invoice_number,
                taxpayer_id
            )
        ).fetchone()

        if existing:

            conn.close()
            return

        conn.execute(
            """
            INSERT INTO invoices
            (
                taxpayer_id,
                invoice_number,
                invoice_date,
                completion_date,
                gross_amount,
                source_system,
                nav_transaction_id
            )
            VALUES
            (
                ?,?,?,?,?,?,?
            )
            """,
            (
                taxpayer_id,
                invoice_number,
                invoice_date,
                completion_date,
                gross_amount,
                "NAV",
                nav_transaction_id
            )
        )

        conn.commit()
        conn.close()
