import base64
import binascii
from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree as ET


class NAVInvoiceParserError(Exception):
    pass


class NAVInvoiceParser:

    @staticmethod
    def local_name(element):
        return element.tag.rsplit("}", 1)[-1]

    @classmethod
    def find_element(cls, root, name):

        for element in root.iter():
            if cls.local_name(element) == name:
                return element

        return None

    @classmethod
    def find_text(cls, root, name):

        if root is None:
            return ""

        element = cls.find_element(root, name)

        if element is None:
            return ""

        return (element.text or "").strip()

    @staticmethod
    def parse_xml(content):

        try:
            if isinstance(content, str):
                content = content.encode("utf-8")

            if b"<!DOCTYPE" in content.upper():
                raise NAVInvoiceParserError(
                    "DTD használata nem engedélyezett."
                )

            return ET.fromstring(content)

        except ET.ParseError as ex:
            raise NAVInvoiceParserError(
                f"Hibás NAV XML: {ex}"
            ) from ex

    @classmethod
    def check_response(cls, root):

        result = cls.find_element(root, "result")

        if result is None:
            raise NAVInvoiceParserError(
                "Hiányzik a NAV válasz eredményblokkja."
            )

        code = cls.find_text(result, "funcCode")

        if code != "OK":

            error_code = cls.find_text(
                result,
                "errorCode"
            )

            message = cls.find_text(
                result,
                "message"
            )

            raise NAVInvoiceParserError(
                f"NAV API-hiba: {error_code or code}. "
                f"{message}"
            )

    @classmethod
    def parse_digest_response(cls, xml_content):

        root = cls.parse_xml(xml_content)

        cls.check_response(root)

        available_pages = cls.find_text(
            root,
            "availablePage"
        )

        try:
            available_pages = int(
                available_pages or 0
            )
        except ValueError as ex:
            raise NAVInvoiceParserError(
                "Érvénytelen NAV oldalszám."
            ) from ex

        invoices = []

        for element in root.iter():

            if cls.local_name(element) != "invoiceDigest":
                continue

            invoice_number = cls.find_text(
                element,
                "invoiceNumber"
            )

            if not invoice_number:
                raise NAVInvoiceParserError(
                    "Hiányzó számlaszám a NAV-listában."
                )

            invoices.append({
                "invoice_number": invoice_number,

                "invoice_operation": cls.find_text(
                    element,
                    "invoiceOperation"
                ),

                "invoice_category": cls.find_text(
                    element,
                    "invoiceCategory"
                ),

                "transaction_id": cls.find_text(
                    element,
                    "transactionId"
                ),

                "invoice_issue_date": cls.find_text(
                    element,
                    "invoiceIssueDate"
                ),

                "supplier_tax_number": cls.find_text(
                    element,
                    "supplierTaxNumber"
                ),

                "supplier_name": cls.find_text(
                    element,
                    "supplierName"
                ),

                "customer_name": cls.find_text(
                    element,
                    "customerName"
                ),

                "batch_index": cls.find_text(
                    element,
                    "batchIndex"
                )
            })

        return {
            "available_pages": available_pages,
            "invoices": invoices
        }

    @classmethod
    def decode_invoice_data(cls, encoded_data):

        if not encoded_data:
            raise NAVInvoiceParserError(
                "Hiányzik a számla XML-adattartalma."
            )

        try:
            raw = base64.b64decode(
                encoded_data,
                validate=True
            )

        except (ValueError, binascii.Error) as ex:
            raise NAVInvoiceParserError(
                "Érvénytelen Base64 számlaadat."
            ) from ex

        if len(raw) > 20 * 1024 * 1024:
            raise NAVInvoiceParserError(
                "A számla XML-adattartalma túl nagy."
            )

        return cls.parse_xml(raw)

    @classmethod
    def parse_invoice_data_response(
        cls,
        xml_content
    ):

        root = cls.parse_xml(xml_content)

        cls.check_response(root)

        encoded = cls.find_text(
            root,
            "invoiceData"
        )

        if not encoded:
            raise NAVInvoiceParserError(
                "A NAV nem adott vissza számlaadatot."
            )

        invoice_root = cls.decode_invoice_data(
            encoded
        )

        return cls.parse_invoice(invoice_root)

    @classmethod
    def parse_invoice(cls, root):

        main = cls.find_element(
            root,
            "invoiceMain"
        )

        if main is None:
            raise NAVInvoiceParserError(
                "Hiányzik az invoiceMain blokk."
            )

        invoice = cls.find_element(
            main,
            "invoice"
        )

        if invoice is None:
            raise NAVInvoiceParserError(
                "Hiányzik az invoice blokk."
            )

        head = cls.find_element(
            invoice,
            "invoiceHead"
        )

        summary = cls.find_element(
            invoice,
            "invoiceSummary"
        )

        if head is None or summary is None:
            raise NAVInvoiceParserError(
                "Hiányos számlafejléc vagy összesítés."
            )

        customer = cls.find_element(
            head,
            "customerInfo"
        )

        customer_tax = cls.find_element(
            customer,
            "customerTaxNumber"
        ) if customer is not None else None

        summary_normal = cls.find_element(
            summary,
            "summaryNormal"
        )

        gross_huf_text = cls.find_text(
            summary_normal,
            "invoiceGrossAmountHUF"
        )

        gross_text = cls.find_text(
            summary_normal,
            "invoiceGrossAmount"
        )

        if not gross_text:
            raise NAVInvoiceParserError(
                "Hiányzik a számla bruttó összege."
            )

        try:
            gross_amount = Decimal(gross_text)

            gross_amount_huf = (
                Decimal(gross_huf_text)
                if gross_huf_text
                else None
            )

        except InvalidOperation as ex:
            raise NAVInvoiceParserError(
                "Érvénytelen számlaösszeg."
            ) from ex

        invoice_number = cls.find_text(
            head,
            "invoiceNumber"
        )

        invoice_date = cls.find_text(
            head,
            "invoiceIssueDate"
        )

        if not invoice_number or not invoice_date:
            raise NAVInvoiceParserError(
                "Hiányzó számlaszám vagy kiállítási dátum."
            )

        return {
            "invoice_number": invoice_number,

            "invoice_date": invoice_date,

            "completion_date": cls.find_text(
                head,
                "invoiceDeliveryDate"
            ),

            "due_date": cls.find_text(
                head,
                "paymentDate"
            ),

            "customer_name": cls.find_text(
                customer,
                "customerName"
            ),

            "customer_tax_number": cls.find_text(
                customer_tax,
                "taxpayerId"
            ),

            "currency": cls.find_text(
                head,
                "currencyCode"
            ) or "HUF",

            "gross_amount": gross_amount,

            "gross_amount_huf": gross_amount_huf,

            "invoice_operation": cls.find_text(
                root,
                "invoiceOperation"
            ),

            "invoice_category": cls.find_text(
                head,
                "invoiceCategory"
            ),

            "original_invoice_number": cls.find_text(
                head,
                "originalInvoiceNumber"
            )
        }
