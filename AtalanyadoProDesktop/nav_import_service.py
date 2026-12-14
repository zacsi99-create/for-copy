import sqlite3

from datetime import datetime
from decimal import Decimal, InvalidOperation

from database import get_connection


class InvoiceImportError(Exception):
    pass


class InvoiceImportService:

    def __init__(self):
        pass

    @staticmethod
    def normalize_text(value):
        return str(value or "").strip()

    @staticmethod
    def normalize_tax_number(value):

        value = str(value or "")

        return "".join(
            character
            for character in value
            if character.isdigit()
        )

    @staticmethod
    def normalize_amount(value):

        try:
            amount = Decimal(str(value))

        except (InvalidOperation, TypeError):
            raise InvoiceImportError(
                "Érvénytelen számlaösszeg."
            )

        if not amount.is_finite():
            raise InvoiceImportError(
                "Nem véges számlaösszeg."
            )

        return amount

    def find_existing_invoice(
        self,
        conn,
        taxpayer_id,
        invoice_number
    ):

        return conn.execute(
            """
            SELECT
                id,
                source_system,
                nav_transaction_id
            FROM invoices
            WHERE taxpayer_id = ?
              AND invoice_number = ?
            """,
            (
                taxpayer_id,
                invoice_number
            )
        ).fetchone()

    def find_partner(
        self,
        conn,
        taxpayer_id,
        partner_name,
        partner_tax_number
    ):

        tax_number = self.normalize_tax_number(
            partner_tax_number
        )

        name = self.normalize_text(
            partner_name
        )

        if tax_number:

            partner = conn.execute(
                """
                SELECT id
                FROM partners
                WHERE taxpayer_id = ?
                  AND tax_number = ?
                LIMIT 1
                """,
                (
                    taxpayer_id,
                    tax_number
                )
            ).fetchone()

            if partner:
                return partner["id"]

        if name and not tax_number:

            partner = conn.execute(
                """
                SELECT id
                FROM partners
                WHERE taxpayer_id = ?
                  AND LOWER(TRIM(name)) = LOWER(?)
                  AND (
                      tax_number IS NULL
                      OR TRIM(tax_number) = ''
                  )
                LIMIT 1
                """,
                (
                    taxpayer_id,
                    name
                )
            ).fetchone()

            if partner:
                return partner["id"]

        return None

    def create_partner(
        self,
        conn,
        taxpayer_id,
        partner_name,
        partner_tax_number
    ):

        name = self.normalize_text(
            partner_name
        )

        tax_number = self.normalize_tax_number(
            partner_tax_number
        )

        if not name:
            raise InvoiceImportError(
                "A NAV-számlából hiányzik "
                "a partner neve."
            )

        cursor = conn.execute(
            """
            INSERT INTO partners (
                taxpayer_id,
                name,
                tax_number
            )
            VALUES (?, ?, ?)
            """,
            (
                taxpayer_id,
                name,
                tax_number or None
            )
        )

        return cursor.lastrowid

    def get_or_create_partner(
        self,
        conn,
        taxpayer_id,
        partner_name,
        partner_tax_number
    ):

        partner_id = self.find_partner(
            conn,
            taxpayer_id,
            partner_name,
            partner_tax_number
        )

        if partner_id is not None:
            return partner_id

        return self.create_partner(
            conn,
            taxpayer_id,
            partner_name,
            partner_tax_number
        )

    def validate_invoice(
        self,
        invoice_number,
        invoice_date,
        gross_amount,
        currency,
        invoice_operation
    ):

        if not invoice_number:
            raise InvoiceImportError(
                "Hiányzó számlaszám."
            )

        if not invoice_date:
            raise InvoiceImportError(
                f"Hiányzó számladátum: {invoice_number}"
            )

        try:
            datetime.strptime(
                invoice_date,
                "%Y-%m-%d"
            )

        except ValueError:
            raise InvoiceImportError(
                f"Érvénytelen számladátum: "
                f"{invoice_number}"
            )

        if invoice_operation != "CREATE":
            raise InvoiceImportError(
                "Módosító vagy sztornószámla "
                "automatikus importja még "
                "nem engedélyezett."
            )

        if currency != "HUF":
            raise InvoiceImportError(
                f"Devizás számla: {invoice_number}. "
                "Az átváltási szabályok "
                "még nincsenek implementálva."
            )

        amount = self.normalize_amount(
            gross_amount
        )

        if amount <= 0:
            raise InvoiceImportError(
                f"Nem pozitív számlaösszeg: "
                f"{invoice_number}"
            )

        if amount != amount.to_integral_value():
            raise InvoiceImportError(
                f"Nem egész forintösszeg: "
                f"{invoice_number}"
            )

        return amount

    def import_invoice(
        self,
        taxpayer_id,
        invoice_number,
        invoice_date,
        completion_date,
        gross_amount,
        partner_name,
        partner_tax_number,
        nav_transaction_id,
        currency="HUF",
        invoice_operation="CREATE",
        due_date=None
    ):

        taxpayer_id = int(taxpayer_id)

        invoice_number = self.normalize_text(
            invoice_number
        )

        invoice_date = self.normalize_text(
            invoice_date
        )

        completion_date = self.normalize_text(
            completion_date
        )

        due_date = self.normalize_text(
            due_date
        )

        partner_name = self.normalize_text(
            partner_name
        )

        currency = self.normalize_text(
            currency
        ).upper()

        invoice_operation = self.normalize_text(
            invoice_operation
        ).upper()

        nav_transaction_id = self.normalize_text(
            nav_transaction_id
        )

        if not nav_transaction_id:
            raise InvoiceImportError(
                "Hiányzó NAV tranzakcióazonosító."
            )

        amount = self.validate_invoice(
            invoice_number,
            invoice_date,
            gross_amount,
            currency,
            invoice_operation
        )

        if not partner_name:
            raise InvoiceImportError(
                f"Hiányzó partnernév: "
                f"{invoice_number}"
            )

        conn = get_connection()

        try:

            conn.execute("BEGIN IMMEDIATE")

            taxpayer = conn.execute(
                """
                SELECT id
                FROM taxpayers
                WHERE id = ?
                """,
                (taxpayer_id,)
            ).fetchone()

            if taxpayer is None:
                raise InvoiceImportError(
                    "A vállalkozó nem található."
                )

            existing = self.find_existing_invoice(
                conn,
                taxpayer_id,
                invoice_number
            )

            if existing is not None:

                if (
                    existing["source_system"] == "NAV"
                    and existing["nav_transaction_id"]
                    == nav_transaction_id
                ):
                    conn.rollback()
                    return False

                raise InvoiceImportError(
                    f"A számla már létezik, "
                    f"de az adatai eltérhetnek: "
                    f"{invoice_number}. "
                    "Kézi ellenőrzés szükséges."
                )

            partner_id = self.get_or_create_partner(
                conn,
                taxpayer_id,
                partner_name,
                partner_tax_number
            )

            cursor = conn.execute(
                """
                INSERT INTO invoices (
                    taxpayer_id,
                    partner_id,
                    invoice_number,
                    invoice_direction,
                    invoice_date,
                    completion_date,
                    due_date,
                    gross_amount,
                    currency,
                    status,
                    nav_transaction_id,
                    nav_invoice_operation,
                    source_system,
                    imported_at,
                    notes
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?
                )
                """,
                (
                    taxpayer_id,
                    partner_id,
                    invoice_number,
                    "OUT",
                    invoice_date,
                    completion_date or None,
                    due_date or None,
                    int(amount),
                    currency,
                    "Open",
                    nav_transaction_id,
                    invoice_operation,
                    "NAV",
                    datetime.now().isoformat(),
                    None
                )
            )

            invoice_id = cursor.lastrowid

            conn.commit()

            return True

        except sqlite3.IntegrityError as ex:

            conn.rollback()

            raise InvoiceImportError(
                "Adatbázis-integritási hiba "
                f"a(z) {invoice_number} számlánál."
            ) from ex

        except Exception:

            conn.rollback()
            raise

        finally:

            conn.close()

    def import_invoices(
        self,
        taxpayer_id,
        invoices
    ):

        imported_count = 0
        skipped_count = 0
        errors = []

        for invoice in invoices:

            invoice_number = self.normalize_text(
                invoice.get("invoice_number")
            )

            try:

                imported = self.import_invoice(
                    taxpayer_id=taxpayer_id,

                    invoice_number=invoice_number,

                    invoice_date=invoice.get(
                        "invoice_date"
                    ),

                    completion_date=invoice.get(
                        "completion_date"
                    ),

                    gross_amount=invoice.get(
                        "gross_amount"
                    ),

                    partner_name=invoice.get(
                        "customer_name"
                    ),

                    partner_tax_number=invoice.get(
                        "customer_tax_number"
                    ),

                    nav_transaction_id=invoice.get(
                        "transaction_id"
                    ),

                    currency=invoice.get(
                        "currency",
                        "HUF"
                    ),

                    invoice_operation=invoice.get(
                        "invoice_operation",
                        "CREATE"
                    ),

                    due_date=invoice.get(
                        "due_date"
                    )
                )

                if imported:
                    imported_count += 1

                else:
                    skipped_count += 1

            except Exception as ex:

                errors.append({
                    "invoice_number": invoice_number,
                    "error": str(ex)
                })

        return {
            "imported_count": imported_count,
            "skipped_count": skipped_count,
            "error_count": len(errors),
            "errors": errors,
            "success": len(errors) == 0
        }
