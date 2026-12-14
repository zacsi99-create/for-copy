import base64
import unittest
from decimal import Decimal
from xml.etree import ElementTree as ET

from nav_invoice_parser import (
    NAVInvoiceParser,
    NAVInvoiceParserError
)


class TestNAVInvoiceParser(unittest.TestCase):

    def setUp(self):
        self.parser = NAVInvoiceParser()

    def create_invoice_xml(
        self,
        invoice_number="TEST-2026-001",
        amount="500000",
        operation="CREATE"
    ):

        return f"""
        <InvoiceData>
            <invoiceOperation>{operation}</invoiceOperation>
            <invoiceMain>
                <invoice>
                    <invoiceHead>
                        <invoiceNumber>
                            {invoice_number}
                        </invoiceNumber>

                        <invoiceIssueDate>
                            2026-12-01
                        </invoiceIssueDate>

                        <invoiceDeliveryDate>
                            2026-12-01
                        </invoiceDeliveryDate>

                        <paymentDate>
                            2026-12-15
                        </paymentDate>

                        <currencyCode>
                            HUF
                        </currencyCode>

                        <invoiceCategory>
                            NORMAL
                        </invoiceCategory>

                        <customerInfo>
                            <customerName>
                                Teszt Partner Kft.
                            </customerName>

                            <customerTaxNumber>
                                <taxpayerId>
                                    12345678
                                </taxpayerId>
                            </customerTaxNumber>
                        </customerInfo>
                    </invoiceHead>

                    <invoiceSummary>
                        <summaryNormal>
                            <invoiceGrossAmount>
                                {amount}
                            </invoiceGrossAmount>

                            <invoiceGrossAmountHUF>
                                {amount}
                            </invoiceGrossAmountHUF>
                        </summaryNormal>
                    </invoiceSummary>
                </invoice>
            </invoiceMain>
        </InvoiceData>
        """.encode("utf-8")

    def create_response(self, invoice_xml):

        encoded = base64.b64encode(
            invoice_xml
        ).decode("ascii")

        return f"""
        <QueryInvoiceDataResponse>
            <result>
                <funcCode>OK</funcCode>
            </result>

            <invoiceDataResult>
                <invoiceData>{encoded}</invoiceData>
            </invoiceDataResult>
        </QueryInvoiceDataResponse>
        """

    def test_normal_invoice(self):

        response = self.create_response(
            self.create_invoice_xml()
        )

        result = self.parser.parse_invoice_data_response(
            response
        )

        self.assertEqual(
            result["invoice_number"],
            "TEST-2026-001"
        )

        self.assertEqual(
            result["gross_amount"],
            Decimal("500000")
        )

        self.assertEqual(
            result["currency"],
            "HUF"
        )

        self.assertEqual(
            result["customer_tax_number"],
            "12345678"
        )

    def test_partial_payment_does_not_change_invoice(self):

        response = self.create_response(
            self.create_invoice_xml(
                amount="1000000"
            )
        )

        result = self.parser.parse_invoice_data_response(
            response
        )

        self.assertEqual(
            result["gross_amount"],
            Decimal("1000000")
        )

        self.assertNotIn(
            "payment_date",
            result
        )

    def test_decimal_amount(self):

        response = self.create_response(
            self.create_invoice_xml(
                amount="125000.50"
            )
        )

        result = self.parser.parse_invoice_data_response(
            response
        )

        self.assertEqual(
            result["gross_amount"],
            Decimal("125000.50")
        )

    def test_missing_invoice_number(self):

        response = self.create_response(
            self.create_invoice_xml(
                invoice_number=""
            )
        )

        with self.assertRaises(
            NAVInvoiceParserError
        ):
            self.parser.parse_invoice_data_response(
                response
            )

    def test_invalid_base64(self):

        response = """
        <QueryInvoiceDataResponse>
            <result>
                <funcCode>OK</funcCode>
            </result>

            <invoiceDataResult>
                <invoiceData>
                    INVALID_BASE64!!!
                </invoiceData>
            </invoiceDataResult>
        </QueryInvoiceDataResponse>
        """

        with self.assertRaises(
            NAVInvoiceParserError
        ):
            self.parser.parse_invoice_data_response(
                response
            )

    def test_nav_error_response(self):

        response = """
        <QueryInvoiceDataResponse>
            <result>
                <funcCode>ERROR</funcCode>
                <errorCode>TEST_ERROR</errorCode>
                <message>Hibás kérés</message>
            </result>
        </QueryInvoiceDataResponse>
        """

        with self.assertRaises(
            NAVInvoiceParserError
        ):
            self.parser.parse_invoice_data_response(
                response
            )

    def test_modified_invoice_identification(self):

        response = self.create_response(
            self.create_invoice_xml(
                invoice_number="TEST-2026-M001",
                amount="25000",
                operation="MODIFY"
            )
        )

        result = self.parser.parse_invoice_data_response(
            response
        )

        self.assertEqual(
            result["invoice_operation"],
            "MODIFY"
        )

    def test_storno_identification(self):

        response = self.create_response(
            self.create_invoice_xml(
                invoice_number="TEST-2026-S001",
                amount="-500000",
                operation="STORNO"
            )
        )

        result = self.parser.parse_invoice_data_response(
            response
        )

        self.assertEqual(
            result["invoice_operation"],
            "STORNO"
        )

    def test_digest_response(self):

        response = """
        <QueryInvoiceDigestResponse>
            <result>
                <funcCode>OK</funcCode>
            </result>

            <availablePage>1</availablePage>

            <invoiceDigest>
                <invoiceNumber>
                    TEST-2026-001
                </invoiceNumber>

                <invoiceOperation>
                    CREATE
                </invoiceOperation>

                <transactionId>
                    TEST-TRANSACTION-001
                </transactionId>
            </invoiceDigest>
        </QueryInvoiceDigestResponse>
        """

        result = self.parser.parse_digest_response(
            response
        )

        self.assertEqual(
            result["available_pages"],
            1
        )

        self.assertEqual(
            len(result["invoices"]),
            1
        )

        self.assertEqual(
            result["invoices"][0]["invoice_number"],
            "TEST-2026-001"
        )

    def test_invalid_xml(self):

        with self.assertRaises(
            NAVInvoiceParserError
        ):
            self.parser.parse_xml(
                "<InvalidXML>"
            )

    def test_dtd_rejected(self):

        xml = """
        <!DOCTYPE test [
            <!ENTITY sample "test">
        ]>
        <test>&sample;</test>
        """

        with self.assertRaises(
            NAVInvoiceParserError
        ):
            self.parser.parse_xml(xml)


if __name__ == "__main__":
    unittest.main(verbosity=2)
