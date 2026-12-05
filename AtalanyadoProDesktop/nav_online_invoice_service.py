from datetime import datetime
import hashlib
import uuid

import requests
from lxml import etree


class NAVOnlineInvoiceService:

    BASE_URL = (
        "https://api.onlineszamla.nav.gov.hu"
        "/invoiceService/v3"
    )

    def __init__(
        self,
        technical_user,
        login_name,
        password,
        tax_number,
        signature_key,
        exchange_key,
        software_id
    ):

        self.technical_user = technical_user
        self.login_name = login_name
        self.password = password
        self.tax_number = tax_number
        self.signature_key = signature_key
        self.exchange_key = exchange_key
        self.software_id = software_id

    def _request_id(self):

        return str(uuid.uuid4())

    def _timestamp(self):

        return datetime.utcnow().strftime(
            "%Y-%m-%dT%H:%M:%S.000Z"
        )

    def _password_hash(self):

        return hashlib.sha512(
            self.password.encode("utf-8")
        ).hexdigest().upper()

    def _request_signature(
        self,
        request_id,
        timestamp
    ):

        ts = (
            timestamp
            .replace("-", "")
            .replace(":", "")
            .replace("T", "")
            .replace(".000Z", "")
        )

        return hashlib.sha3_512(
            (
                request_id +
                ts +
                self.signature_key
            ).encode("utf-8")
        ).hexdigest().upper()

    def _post(
        self,
        endpoint,
        xml
    ):

        response = requests.post(
            f"{self.BASE_URL}/{endpoint}",
            data=xml.encode("utf-8"),
            headers={
                "Content-Type": "application/xml"
            },
            timeout=60
        )

        response.raise_for_status()

        return response.text

    def build_query_invoice_digest_request(
        self,
        date_from,
        date_to
    ):

        request_id = self._request_id()

        timestamp = self._timestamp()

        signature = (
            self._request_signature(
                request_id,
                timestamp
            )
        )

        return f"""
<QueryInvoiceDigestRequest xmlns="http://schemas.nav.gov.hu/OSA/3.0/api">

<header>
    <requestId>{request_id}</requestId>
    <timestamp>{timestamp}</timestamp>
    <requestVersion>3.0</requestVersion>
    <headerVersion>1.0</headerVersion>
</header>

<user>
    <login>{self.login_name}</login>

    <passwordHash cryptoType="SHA-512">
        {self._password_hash()}
    </passwordHash>

    <taxNumber>
        {self.tax_number}
    </taxNumber>

    <requestSignature>
        {signature}
    </requestSignature>
</user>

<software>

    <softwareId>
        {self.software_id}
    </softwareId>

    <softwareName>
        AtalanyadoPro
    </softwareName>

    <softwareOperation>
        LOCAL_SOFTWARE
    </softwareOperation>

    <softwareMainVersion>
        1.0
    </softwareMainVersion>

    <softwareDevName>
        AtalanyadoPro
    </softwareDevName>

    <softwareDevContact>
        support@atalanyadopro.local
    </softwareDevContact>

    <softwareDevCountryCode>
        HU
    </softwareDevCountryCode>

    <softwareDevTaxNumber>
        00000000
    </softwareDevTaxNumber>

</software>

<invoiceDirection>
    OUTBOUND
</invoiceDirection>

<invoiceQueryParams>

    <mandatoryQueryParams>

        <invoiceIssueDate>

            <dateFrom>
                {date_from}
            </dateFrom>

            <dateTo>
                {date_to}
            </dateTo>

        </invoiceIssueDate>

    </mandatoryQueryParams>

</invoiceQueryParams>

</QueryInvoiceDigestRequest>
"""

    def query_invoice_digest(
        self,
        date_from,
        date_to
    ):

        xml = (
            self.build_query_invoice_digest_request(
                date_from,
                date_to
            )
        )

        return self._post(
            "queryInvoiceDigest",
            xml
        )

    def parse_invoice_digest_response(
        self,
        xml_text
    ):

        root = etree.fromstring(
            xml_text.encode("utf-8")
        )

        result = []

        digests = root.xpath(
            "//*[local-name()='invoiceDigest']"
        )

        for digest in digests:

            item = {
                "invoice_number": "",
                "invoice_operation": "",
                "invoice_category": "",
                "transaction_id": ""
            }

            invoice_number = digest.xpath(
                "./*[local-name()='invoiceNumber']/text()"
            )

            if invoice_number:
                item["invoice_number"] = (
                    invoice_number[0]
                )

            invoice_operation = digest.xpath(
                "./*[local-name()='invoiceOperation']/text()"
            )

            if invoice_operation:
                item["invoice_operation"] = (
                    invoice_operation[0]
                )

            invoice_category = digest.xpath(
                "./*[local-name()='invoiceCategory']/text()"
            )

            if invoice_category:
                item["invoice_category"] = (
                    invoice_category[0]
                )

            transaction_id = digest.xpath(
                "./*[local-name()='transactionId']/text()"
            )

            if transaction_id:
                item["transaction_id"] = (
                    transaction_id[0]
                )

            result.append(item)

        return result

    def build_query_invoice_data_request(
        self,
        transaction_id
    ):

        request_id = self._request_id()

        timestamp = self._timestamp()

        signature = (
            self._request_signature(
                request_id,
                timestamp
            )
        )

        return f"""
<QueryInvoiceDataRequest xmlns="http://schemas.nav.gov.hu/OSA/3.0/api">

<header>
    <requestId>{request_id}</requestId>
    <timestamp>{timestamp}</timestamp>
    <requestVersion>3.0</requestVersion>
    <headerVersion>1.0</headerVersion>
</header>

<user>

    <login>{self.login_name}</login>

    <passwordHash cryptoType="SHA-512">
        {self._password_hash()}
    </passwordHash>

    <taxNumber>
        {self.tax_number}
    </taxNumber>

    <requestSignature>
        {signature}
    </requestSignature>

</user>

<software>

    <softwareId>
        {self.software_id}
    </softwareId>

</software>

<invoiceNumberQuery>

    <transactionId>
        {transaction_id}
    </transactionId>

</invoiceNumberQuery>

</QueryInvoiceDataRequest>
"""

    def query_invoice_data(
        self,
        transaction_id
    ):

        xml = (
            self.build_query_invoice_data_request(
                transaction_id
            )
        )

        return self._post(
            "queryInvoiceData",
            xml
        )

    def parse_invoice_data_response(
        self,
        xml_text
    ):

        root = etree.fromstring(
            xml_text.encode("utf-8")
        )

        def get_value(xpath):

            result = root.xpath(xpath)

            if result:
                return result[0]

            return ""

        gross_amount = get_value(
            "//*[local-name()='invoiceGrossAmount']/text()"
        )

        try:
            gross_amount = float(gross_amount)
        except Exception:
            gross_amount = 0

        return {

            "invoice_number": get_value(
                "//*[local-name()='invoiceNumber']/text()"
            ),

            "invoice_date": get_value(
                "//*[local-name()='invoiceIssueDate']/text()"
            ),

            "completion_date": get_value(
                "//*[local-name()='invoiceDeliveryDate']/text()"
            ),

            "due_date": get_value(
                "//*[local-name()='paymentDate']/text()"
            ),

            "customer_name": get_value(
                "//*[local-name()='customerName']/text()"
            ),

            "customer_tax_number": get_value(
                "//*[local-name()='taxpayerId']/text()"
            ),

            "gross_amount": gross_amount
        }

    def query_invoices(
        self,
        date_from,
        date_to
    ):

        digest_response = (
            self.query_invoice_digest(
                date_from,
                date_to
            )
        )

        digests = (
            self.parse_invoice_digest_response(
                digest_response
            )
        )

        invoices = []

        for digest in digests:

            transaction_id = (
                digest["transaction_id"]
            )

            if not transaction_id:
                continue

            invoice_response = (
                self.query_invoice_data(
                    transaction_id
                )
            )

            invoice = (
                self.parse_invoice_data_response(
                    invoice_response
                )
            )

            invoice["transaction_id"] = (
                transaction_id
            )

            invoice["invoice_operation"] = (
                digest["invoice_operation"]
            )

            invoices.append(
                invoice
            )

        return invoices

    def test_connection(self):

        try:

            self.build_query_invoice_digest_request(
                "2026-01-01",
                "2026-01-02"
            )

            return True

        except Exception:

            return False
