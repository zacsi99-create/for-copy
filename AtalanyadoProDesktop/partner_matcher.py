from database import get_connection


class PartnerMatcher:

    def get_or_create_partner(
        self,
        taxpayer_id,
        partner_name,
        partner_tax_number=None
    ):

        conn = get_connection()

        partner = None

        if partner_tax_number:

            partner = conn.execute(
                """
                SELECT id
                FROM partners
                WHERE taxpayer_id = ?
                AND tax_number = ?
                """,
                (
                    taxpayer_id,
                    partner_tax_number
                )
            ).fetchone()

        if partner is None:

            partner = conn.execute(
                """
                SELECT id
                FROM partners
                WHERE taxpayer_id = ?
                AND name = ?
                """,
                (
                    taxpayer_id,
                    partner_name
                )
            ).fetchone()

        if partner:

            partner_id = partner["id"]

        else:

            cur = conn.execute(
                """
                INSERT INTO partners
                (
                    taxpayer_id,
                    name,
                    tax_number
                )
                VALUES
                (
                    ?,?,?
                )
                """,
                (
                    taxpayer_id,
                    partner_name,
                    partner_tax_number
                )
            )

            partner_id = cur.lastrowid

        conn.commit()
        conn.close()

        return partner_id
