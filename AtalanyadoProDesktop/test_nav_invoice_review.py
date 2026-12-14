"""NAV számlaellenőrzés offline egységtesztjei.

Futtatás: python test_nav_invoice_review.py
Nem igényel NAV-azonosítókat, hálózatot vagy adatbázist.
"""
import unittest
from decimal import Decimal

from nav_invoice_review import NAVInvoiceReview


def invoice(**overrides):
    data = {
        "invoice_number": "TESZT-2026-001",
        "invoice_date": "2026-12-01",
        "gross_amount": Decimal("125000"),
        "currency": "HUF",
        "invoice_operation": "CREATE",
        "transaction_id": "TEST-TRANSACTION-001",
        "original_invoice_number": "",
    }
    data.update(overrides)
    return data


class TestNAVInvoiceReview(unittest.TestCase):
    def setUp(self):
        self.review = NAVInvoiceReview()

    def test_normal_invoice_ready(self):
        result = self.review.classify_invoice(invoice())
        self.assertEqual(result["status"], "READY")
        self.assertEqual(result["data"]["gross_amount"], Decimal("125000"))

    def test_modify_requires_review(self):
        result = self.review.classify_invoice(invoice(invoice_operation="MODIFY"))
        self.assertEqual(result["status"], "REVIEW")

    def test_storno_requires_review(self):
        result = self.review.classify_invoice(invoice(invoice_operation="STORNO"))
        self.assertEqual(result["status"], "REVIEW")

    def test_foreign_currency_requires_review(self):
        result = self.review.classify_invoice(invoice(currency="EUR"))
        self.assertEqual(result["status"], "REVIEW")

    def test_missing_transaction_requires_review(self):
        result = self.review.classify_invoice(invoice(transaction_id=""))
        self.assertEqual(result["status"], "REVIEW")

    def test_negative_amount_requires_review(self):
        result = self.review.classify_invoice(invoice(gross_amount=-1))
        self.assertEqual(result["status"], "REVIEW")

    def test_fractional_huf_requires_review(self):
        result = self.review.classify_invoice(invoice(gross_amount="125000.50"))
        self.assertEqual(result["status"], "REVIEW")

    def test_invalid_date_is_error(self):
        result = self.review.classify_invoice(invoice(invoice_date="2026-02-30"))
        self.assertEqual(result["status"], "ERROR")

    def test_missing_number_is_error(self):
        result = self.review.classify_invoice(invoice(invoice_number=""))
        self.assertEqual(result["status"], "ERROR")

    def test_nonfinite_amount_is_error(self):
        result = self.review.classify_invoice(invoice(gross_amount="NaN"))
        self.assertEqual(result["status"], "ERROR")

    def test_duplicate_is_skipped(self):
        result = self.review.process_invoices([invoice(), invoice()])
        self.assertEqual(result["ready"], 1)
        self.assertEqual(result["skipped"], 1)
        self.assertEqual(result["total"], 2)

    def test_distinct_transactions_not_duplicates(self):
        result = self.review.process_invoices([
            invoice(), invoice(transaction_id="TEST-TRANSACTION-002")
        ])
        self.assertEqual(result["ready"], 2)
        self.assertEqual(result["skipped"], 0)

    def test_mixed_summary(self):
        result = self.review.process_invoices([
            invoice(),
            invoice(invoice_number="TESZT-M", invoice_operation="MODIFY"),
            invoice(invoice_number="TESZT-E", invoice_date="rossz"),
        ])
        self.assertEqual((result["ready"], result["review"], result["error"]), (1, 1, 1))
        self.assertEqual(len(result["results"]), 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
