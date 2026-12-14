from decimal import Decimal, InvalidOperation
from datetime import date


class NAVInvoiceReviewError(Exception):
    pass


class NAVInvoiceReview:

    OPERATIONS = {
        "CREATE",
        "MODIFY",
        "STORNO"
    }

    def __init__(self):
        self.results = []

    @staticmethod
    def normalize(value):
        return str(value or "").strip()

    @staticmethod
    def normalize_amount(value):

        try:
            amount = Decimal(str(value))

        except (InvalidOperation, TypeError):
            raise NAVInvoiceReviewError(
                "Érvénytelen számlaösszeg."
            )

        if not amount.is_finite():
            raise NAVInvoiceReviewError(
                "Nem véges számlaösszeg."
            )

        return amount

    def validate_invoice(self, invoice):

        required = [
            "invoice_number",
            "invoice_date",
            "gross_amount"
        ]

        missing = [
            field
            for field in required
            if invoice.get(field) in (None, "")
        ]

        if missing:
            raise NAVInvoiceReviewError(
                "Hiányzó számlaadatok: "
                + ", ".join(missing)
            )

        try:
            date.fromisoformat(
                invoice["invoice_date"]
            )

        except (ValueError, TypeError):
            raise NAVInvoiceReviewError(
                "Érvénytelen számladátum."
            )

        amount = self.normalize_amount(
            invoice["gross_amount"]
        )

        operation = self.normalize(
            invoice.get("invoice_operation")
        ).upper()

        if operation not in self.OPERATIONS:
            raise NAVInvoiceReviewError(
                f"Ismeretlen NAV művelet: {operation}"
            )

        return {
            "invoice_number": self.normalize(
                invoice["invoice_number"]
            ),
            "invoice_date": invoice["invoice_date"],
            "gross_amount": amount,
            "currency": self.normalize(
                invoice.get("currency", "HUF")
            ).upper(),
            "operation": operation,
            "original_invoice_number": self.normalize(
                invoice.get("original_invoice_number")
            ),
            "transaction_id": self.normalize(
                invoice.get("transaction_id")
            )
        }

    def classify_invoice(self, invoice):

        try:
            data = self.validate_invoice(invoice)

        except NAVInvoiceReviewError as ex:
            return {
                "status": "ERROR",
                "invoice_number": self.normalize(
                    invoice.get("invoice_number")
                ),
                "reason": str(ex),
                "data": None
            }

        operation = data["operation"]
        amount = data["gross_amount"]
        currency = data["currency"]

        if operation == "STORNO":

            return {
                "status": "REVIEW",
                "invoice_number": data["invoice_number"],
                "reason": "Sztornószámla: kézi ellenőrzés.",
                "data": data
            }

        if operation == "MODIFY":

            return {
                "status": "REVIEW",
                "invoice_number": data["invoice_number"],
                "reason": "Módosító számla: kézi ellenőrzés.",
                "data": data
            }

        if currency != "HUF":

            return {
                "status": "REVIEW",
                "invoice_number": data["invoice_number"],
                "reason": "Devizás számla: átváltás szükséges.",
                "data": data
            }

        if amount <= 0:

            return {
                "status": "REVIEW",
                "invoice_number": data["invoice_number"],
                "reason": "Nem pozitív számlaösszeg.",
                "data": data
            }

        if amount != amount.to_integral_value():

            return {
                "status": "REVIEW",
                "invoice_number": data["invoice_number"],
                "reason": "Nem egész forintösszeg.",
                "data": data
            }

        if not data["transaction_id"]:

            return {
                "status": "REVIEW",
                "invoice_number": data["invoice_number"],
                "reason": "Hiányzó NAV tranzakcióazonosító.",
                "data": data
            }

        return {
            "status": "READY",
            "invoice_number": data["invoice_number"],
            "reason": "",
            "data": data
        }

    def process_invoices(self, invoices):

        results = []
        seen = set()

        for invoice in invoices:

            result = self.classify_invoice(invoice)

            data = result["data"]

            if data is not None:

                key = (
                    data["invoice_number"],
                    data["operation"],
                    data["transaction_id"]
                )

                if key in seen:

                    result = {
                        "status": "SKIPPED",
                        "invoice_number": data["invoice_number"],
                        "reason": "Duplikált NAV találat.",
                        "data": data
                    }

                else:
                    seen.add(key)

            results.append(result)

        self.results = results

        return self.get_summary()

    def get_summary(self):

        statuses = [
            "READY",
            "REVIEW",
            "ERROR",
            "SKIPPED"
        ]

        counts = {
            status: sum(
                1
                for item in self.results
                if item["status"] == status
            )
            for status in statuses
        }

        return {
            "total": len(self.results),
            "ready": counts["READY"],
            "review": counts["REVIEW"],
            "error": counts["ERROR"],
            "skipped": counts["SKIPPED"],
            "results": self.results
        }

    def get_ready_invoices(self):

        return [
            item["data"]
            for item in self.results
            if item["status"] == "READY"
        ]

    def get_review_invoices(self):

        return [
            item
            for item in self.results
            if item["status"] in ("REVIEW", "ERROR")
        ]
