def get_invoice_balance(
    self,
    invoice_id
):

    conn = get_connection()

    invoice = conn.execute(
        """
        SELECT
            gross_amount
        FROM invoices
        WHERE id = ?
        """,
        (
            invoice_id,
        )
    ).fetchone()

    payments = conn.execute(
        """
        SELECT
            COALESCE(
                SUM(amount),
                0
            ) total_paid
        FROM invoice_payments
        WHERE invoice_id = ?
        """,
        (
            invoice_id,
        )
    ).fetchone()

    conn.close()

    gross_amount = (
        invoice["gross_amount"] or 0
    )

    total_paid = (
        payments["total_paid"] or 0
    )

    return {
        "gross_amount":
            gross_amount,

        "paid_amount":
            total_paid,

        "remaining_amount":
            gross_amount - total_paid
    }
