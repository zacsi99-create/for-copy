from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation

from database import get_connection


class ReconciliationError(Exception):
    pass


class RevenueReconciliation:

    def __init__(self, taxpayer_id, tax_year):

        self.taxpayer_id = int(taxpayer_id)
        self.tax_year = int(tax_year)

        if not 2000 <= self.tax_year <= 2100:
            raise ValueError("Æ%rvÆcnytelen adÆˆÆcv.")

    @staticmethod
    def decimal_value(value):

        try:
            result = Decimal(str(value))

        except (InvalidOperation, TypeError) as ex:
            raise ReconciliationError(
                "Æ%rvÆcnytelen pÆcnzÆsszeg."
            ) from ex

        if not result.is_finite():
            raise ReconciliationError(
                "Nem vÆcges pÆcnzÆsszeg."
            )

        return result

    @staticmethod
    def format_amount(value):

        amount = Decimal(str(value))

        return format(amount, "f")

    def load_invoices(self):

        conn = get_connection()

        try:
            rows = conn.execute(
                """
                SELECT
                    i.id,
                    i.invoice_number,
                    i.invoice_date,
                    i.gross_amount,
                    i.currency,
                    i.source_system,
                    i.nav_invoice_operation,
                    i.partner_id,
                    p.name AS partner_name
                FROM invoices i
                LEFT JOIN partners p
                    ON p.id = i.partner_id
                   AND p.taxpayer_id = i.taxpayer_id
                WHERE i.taxpayer_id = ?
                ORDER BY i.invoice_date, i.id
                """,
                (self.taxpayer_id,)
            ).fetchall()

            return [dict(row) for row in rows]

        finally:
            conn.close()

    def load_payments(self):

        conn = get_connection()

        try:
            rows = conn.execute(
                """
                SELECT
                    ip.id,
                    ip.invoice_id,
                    ip.payment_date,
                    ip.amount,
                    ip.statement_number,
                    ip.statement_date
                FROM invoice_payments ip
                JOIN invoices i
                    ON i.id = ip.invoice_id
                WHERE i.taxpayer_id = ?
                ORDER BY ip.payment_date, ip.id
                """,
                (self.taxpayer_id,)
            ).fetchall()

            return [dict(row) for row in rows]

        finally:
            conn.close()

    def reconcile(self):

        invoices = self.load_invoices()
        payments = self.load_payments()

        payments_by_invoice = defaultdict(list)

        for payment in payments:
            payments_by_invoice[
                payment["invoice_id"]
            ].append(payment)

        results = []

        annual_revenue = Decimal("0")

        monthly_revenues = {
            month: Decimal("0")
            for month in range(1, 13)
        }

        summary = {
            "total_invoices": 0,
            "open_invoices": 0,
            "partial_invoices": 0,
            "paid_invoices": 0,
            "overpaid_invoices": 0,
            "review_invoices": 0,
            "total_payments": len(payments),
            "annual_revenue": 0,
            "monthly_revenues": {},
            "results": []
        }

        for invoice in invoices:

            invoice_id = invoice["id"]

            invoice_payments = payments_by_invoice[
                invoice_id
            ]

            gross_amount = self.decimal_value(
                invoice["gross_amount"]
            )

            total_paid = Decimal("0")

            issues = []

            if gross_amount <= 0:
                issues.append(
                    "Nem pozitÆðv szÆómlaÆsszeg."
                )

            currency = (
                invoice["currency"] or "HUF"
            ).upper()

            if currency != "HUF":
                issues.append(
                    "DevizÆós szÆómla: a kiegyenlÆðtÆcs "
                    "Æcs a forintbevÆctel kÆ•lÆn "
                    "ellen‘'rzÆcst igÆcnyel."
                )

            operation = (
                invoice["nav_invoice_operation"] or ""
            ).upper()

            if operation in ("MODIFY", "STORNO"):
                issues.append(
                    "MÆˆdosÆðtÆˆ vagy sztornÆˆszÆómla."
                )

            for payment in invoice_payments:

                amount = self.decimal_value(
                    payment["amount"]
                )

                total_paid += amount

                if amount <= 0:
                    issues.append(
                        f"Nem pozitÆðv kiegyenlÆðtÆcs: "
                        f"{payment['id']}"
                    )

                try:
                    payment_date = date.fromisoformat(
                        payment["payment_date"]
                    )

                except (ValueError, TypeError):
                    issues.append(
                        f"HibÆós beÆcrkezÆcsi dÆótum: "
                        f"{payment['id']}"
                    )
                    continue

                if not payment["statement_number"]:
                    issues.append(
                        f"HiÆónyzÆˆ kivonatszÆóm: "
                        f"{payment['id']}"
                    )

                if (
                    payment_date.year == self.tax_year
                    and currency == "HUF"
                    and operation not in ("MODIFY", "STORNO")
                    and amount > 0
                ):

                    annual_revenue += amount

                    monthly_revenues[
                        payment_date.month
                    ] += amount

            remaining = gross_amount - total_paid

            if total_paid < 0:
                status = "REVIEW"

            elif total_paid == 0:
                status = "OPEN"

            elif total_paid < gross_amount:
                status = "PARTIAL"

            elif total_paid == gross_amount:
                status = "PAID"

            else:
                status = "OVERPAID"

                issues.append(
                    "A kiegyenlÆðtÆcsek Æsszege "
                    "meghaladja a szÆómla ÆsszegÆct."
                )

            if status == "OPEN":
                summary["open_invoices"] += 1

            elif status == "PARTIAL":
                summary["partial_invoices"] += 1

            elif status == "PAID":
                summary["paid_invoices"] += 1

            elif status == "OVERPAID":
                summary["overpaid_invoices"] += 1

            if issues:
                summary["review_invoices"] += 1

            results.append({
                "invoice_id": invoice_id,
                "invoice_number": invoice["invoice_number"],
                "invoice_date": invoice["invoice_date"],
                "partner_name": invoice["partner_name"] or "",
                "currency": currency,
                "source_system": invoice["source_system"],
                "gross_amount": gross_amount,
                "paid_amount": total_paid,
                "remaining_amount": remaining,
                "payment_count": len(invoice_payments),
                "status": status,
                "issues": list(dict.fromkeys(issues))
            })

        summary["total_invoices"] = len(invoices)

        summary["annual_revenue"] = annual_revenue

        summary["monthly_revenues"] = monthly_revenues

        summary["results"] = results

        return summary

    def get_invoice_balance(self, invoice_id):

        result = self.reconcile()

        for invoice in result["results"]:

            if invoice["invoice_id"] == int(invoice_id):
                return invoice

        raise ReconciliationError(
            "A szÆómla nem talÆólhatÆˆ "
            "az aktÆðv vÆóllalkozÆˆnÆól."
        )

    def get_monthly_revenues(self):

        return self.reconcile()[
            "monthly_revenues"
        ]

    def get_annual_revenue(self):

        return self.reconcile()[
            "annual_revenue"
        ]

    def get_review_items(self):

        result = self.reconcile()

        return [
            invoice
            for invoice in result["results"]
            if invoice["issues"]
        ]

    def validate_revenue_register(self):

        result = self.reconcile()

        issues = self.get_review_items()

        return {
            "valid": len(issues) == 0,
            "taxpayer_id": self.taxpayer_id,
            "tax_year": self.tax_year,
            "annual_revenue": result["annual_revenue"],
            "issue_count": len(issues),
            "issues": issues
        }

    def get_receivables_as_of(self, cutoff_date, include_settled=False):
        """Return HUF invoice balances at a cutoff date; no database writes.

        This is a receivables snapshot, not an accounting or tax declaration.
        The method does not change the existing reconcile() calculations.
        """
        if isinstance(cutoff_date, str):
            try:
                cutoff = date.fromisoformat(cutoff_date)
            except ValueError as exc:
                raise ReconciliationError("Érvénytelen fordulónap (ÉÉÉÉ-HH-NN).") from exc
        elif isinstance(cutoff_date, date):
            cutoff = cutoff_date
        else:
            raise ReconciliationError("Érvénytelen fordulónap.")

        conn = get_connection()
        try:
            invoices = conn.execute(
                """SELECT i.id, i.invoice_number, i.invoice_date, i.due_date,
                          i.gross_amount, i.currency, i.nav_invoice_operation,
                          i.partner_id, p.name AS partner_name, p.tax_number AS partner_tax_number
                   FROM invoices i
                   LEFT JOIN partners p ON p.id=i.partner_id AND p.taxpayer_id=i.taxpayer_id
                   WHERE i.taxpayer_id=? AND i.invoice_date<=?
                   ORDER BY i.invoice_date, i.id""",
                (self.taxpayer_id, cutoff.isoformat()),
            ).fetchall()
            payments = conn.execute(
                """SELECT ip.invoice_id, ip.payment_date, ip.amount
                   FROM invoice_payments ip
                   JOIN invoices i ON i.id=ip.invoice_id
                   WHERE i.taxpayer_id=? AND ip.payment_date<=?""",
                (self.taxpayer_id, cutoff.isoformat()),
            ).fetchall()
        finally:
            conn.close()

        totals = defaultdict(lambda: Decimal("0"))
        for payment in payments:
            try:
                date.fromisoformat(payment["payment_date"])
            except (TypeError, ValueError) as exc:
                raise ReconciliationError("Hibás kiegyenlítési dátum.") from exc
            totals[payment["invoice_id"]] += self.decimal_value(payment["amount"])

        rows = []
        total_outstanding = Decimal("0")
        total_overdue = Decimal("0")
        review_count = 0
        for invoice in invoices:
            try:
                invoice_date = date.fromisoformat(invoice["invoice_date"])
                due = date.fromisoformat(invoice["due_date"]) if invoice["due_date"] else None
            except (TypeError, ValueError) as exc:
                raise ReconciliationError("Hibás számla- vagy fizetési határidő.") from exc
            gross = self.decimal_value(invoice["gross_amount"])
            paid = totals[invoice["id"]]
            balance = gross - paid
            currency = (invoice["currency"] or "HUF").upper()
            operation = (invoice["nav_invoice_operation"] or "").upper()
            issues = []
            if currency != "HUF":
                issues.append("Devizás számla: nincs forintra átszámítva.")
            if operation in ("MODIFY", "STORNO"):
                issues.append("Módosító/sztornó számla: külön egyeztetendő.")
            if gross <= 0 or paid < 0 or balance < 0:
                issues.append("Nem pozitív számla, negatív befizetés vagy túlfizetés.")
            if due is None:
                issues.append("Hiányzó fizetési határidő.")
            if issues:
                review_count += 1
            if balance <= 0 and not include_settled:
                continue
            days_overdue = max((cutoff - due).days, 0) if due and balance > 0 else 0
            overdue = balance if days_overdue > 0 else Decimal("0")
            # Do not aggregate non-HUF or adjustment items into HUF totals.
            eligible = currency == "HUF" and operation not in ("MODIFY", "STORNO") and gross > 0 and balance >= 0
            if eligible:
                total_outstanding += balance
                total_overdue += overdue
            rows.append({
                "invoice_id": invoice["id"],
                "invoice_number": invoice["invoice_number"],
                "partner_id": invoice["partner_id"],
                "partner_name": invoice["partner_name"] or "",
                "partner_tax_number": invoice["partner_tax_number"] or "",
                "invoice_date": invoice_date.isoformat(),
                "due_date": due.isoformat() if due else None,
                "currency": currency,
                "gross_amount": gross,
                "paid_as_of": paid,
                "outstanding_as_of": balance,
                "days_overdue": days_overdue,
                "overdue_amount": overdue,
                "issues": issues,
                "included_in_huf_totals": eligible,
            })
        return {
            "taxpayer_id": self.taxpayer_id,
            "cutoff_date": cutoff.isoformat(),
            "currency": "HUF",
            "total_outstanding_huf": total_outstanding,
            "total_overdue_huf": total_overdue,
            "review_count": review_count,
            "rows": rows,
        }
