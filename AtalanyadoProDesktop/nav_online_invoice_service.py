import hashlib
import secrets
from datetime import date, datetime, timezone
from xml.etree import ElementTree as ET

import requests

from nav_invoice_parser import (
    NAVInvoiceParser,
    NAVInvoiceParserError
)


class NAVOnlineInvoiceService:

    API_NS = "http://schemas.nav.gov.hu/OSA/3.0/api"
    COMMON_NS = "http://schemas.nav.gov.hu/NTCA/1.0/common"

    PROD_URL = (
        "https://api.onlineszamla.nav.gov.hu"
        "/invoiceService/v3"
    )

    TEST_URL = (
        "https://api-test.onlineszamla.nav.gov.hu"
        "/invoiceService/v3"
    )

    MAX_PAGES = 100
    MAX_INVOICES = 10000

    def __init__(
        self,
        technical_user,
        login_name,
        password,
        tax_number,
        signature_key,
        exchange_key,
        software_id,
        test_mode=False
    ):

        self.technical_user = technical_user
        self.login_name = login_name
        self.password = password
        self.tax_number = tax_number
        self.signature_key = signature_key
        self.exchange_key = exchange_key
        self.software_id = software_id

        self.base_url = (
            self.TEST_URL
            if test_mode
            else self.PROD_URL
        )

        self.session = requests.Session()
        self.parser = NAVInvoiceParser()

    def _request_id(self):

        return "RID" + secrets.token_hex(12).upper()

    def _timestamp(self):

        return datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%S.000Z")

    def _password_hash(self):

        return hashlib.sha512(
            self.password.encode("utf-8")
        ).hexdigest().upper()

    def _request_signature(
        self,
        request_id,
        timestamp
    ):

        compact = (
            timestamp[:19]
            .replace("-", "")
            .replace(":", "")
            .replace("T", "")
        )

        raw = (
            request_id
            + compact
            + self.signature_key
        )

        return hashlib.sha3_512(
            raw.encode("utf-8")
        ).hexdigest().upper()

    @staticmethod
    def _add(parent, namespace, name, value):

        element = ET.SubElement(
            parent,
            f"{{{namespace}}}{name}"
        )

        element.text = str(value)

        return element

    def _build_request(self, operation):

        ET.register_namespace("", self.API_NS)
        ET.register_namespace("common", self.COMMON_NS)

        request_id = self._request_id()
        timestamp = self._timestamp()

        root = ET.Element(
            f"{{{self.API_NS}}}{operation}Request"
        )

        header = ET.SubElement(
            root,
            f"{{{self.COMMON_NS}}}header"
        )

        for name, value in (
            ("requestId", request_id),
            ("timestamp", timestamp),
            ("requestVersion", "3.0"),
            ("headerVersion", "1.0")
        ):
            self._add(
                header,
                self.COMMON_NS,
                name,
                value
            )

        user = ET.SubElement(
            root,
            f"{{{self.COMMON_NS}}}user"
        )

        self._add(
            user,
            self.COMMON_NS,
            "login",
            self.login_name
        )

        password_hash = self._add(
            user,
            self.COMMON_NS,
            "passwordHash",
            self._password_hash()
        )

        password_hash.set("cryptoType", "SHA-512")

        self._add(
            user,
            self.COMMON_NS,
            "taxNumber",
            self.tax_number[:8]
        )

        signature = self._add(
            user,
            self.COMMON_NS,
            "requestSignature",
            self._request_signature(
                request_id,
                timestamp
            )
        )

        signature.set("cryptoType", "SHA3-512")

        software = ET.SubElement(
            root,
            f"{{{self.API_NS}}}software"
        )

        software_fields = {
            "softwareId": self.software_id,
            "softwareName": "AtalanyadoPro",
            "softwareOperation": "LOCAL_SOFTWARE",
            "softwareMainVersion": "0.1",
            "softwareDevName": "AtalanyadoPro",
            "softwareDevContact": "development@localhost",
            "softwareDevCountryCode": "HU"
        }

        for name, value in software_fields.items():
            self._add(
                software,
                self.API_NS,
                name,
                value
            )

        return root

    @staticmethod
    def _serialize(root):

        return ET.tostring(
            root,
            encoding="utf-8",
            xml_declaration=True
        )

    def _post(self, operation, root):

        xml_data = self._serialize(root)

        try:

            response = self.session.post(
                f"{self.base_url}/{operation}",
                data=xml_data,
                headers={
                    "Content-Type":
                        "application/xml; charset=utf-8",
                    "Accept": "application/xml"
                },
                timeout=(10, 60)
            )

            response.raise_for_status()

        except requests.RequestException as ex:

            raise RuntimeError(
                f"NAV HTTP vagy hálózati hiba: "
                f"{type(ex).__name__}"
            ) from ex

        try:

            result = ET.fromstring(
                response.content
            )

        except ET.ParseError as ex:

            raise RuntimeError(
                "A NAV válasza nem érvényes XML."
            ) from ex

        self.parser.check_response(result)

        return result

    def query_invoice_digest(
        self,
        date_from,
        date_to,
        page=1
    ):

        start = date.fromisoformat(date_from)
        end = date.fromisoformat(date_to)

        if start > end:
            raise ValueError(
                "A kezdődátum későbbi a záródátumnál."
            )

        if page < 1:
            raise ValueError(
                "Érvénytelen oldalszám."
            )

        root = self._build_request(
            "QueryInvoiceDigest"
        )

        self._add(
            root,
            self.API_NS,
            "page",
            page
        )

        self._add(
            root,
            self.API_NS,
            "invoiceDirection",
            "OUTBOUND"
        )

        params = ET.SubElement(
            root,
            f"{{{self.API_NS}}}invoiceQueryParams"
        )

        mandatory = ET.SubElement(
            params,
            f"{{{self.API_NS}}}mandatoryQueryParams"
        )

        issue_date = ET.SubElement(
            mandatory,
            f"{{{self.API_NS}}}invoiceIssueDate"
        )

        self._add(
            issue_date,
            self.API_NS,
            "dateFrom",
            date_from
        )

        self._add(
            issue_date,
            self.API_NS,
            "dateTo",
            date_to
        )

        return self._post(
            "queryInvoiceDigest",
            root
        )

    def query_invoice_data(
        self,
        invoice_number,
        batch_index=None
    ):

        if not invoice_number:
            raise ValueError(
                "A számlaszám kötelező."
            )

        root = self._build_request(
            "QueryInvoiceData"
        )

        query = ET.SubElement(
            root,
            f"{{{self.API_NS}}}invoiceNumberQuery"
        )

        self._add(
            query,
            self.API_NS,
            "invoiceNumber",
            invoice_number
        )

        self._add(
            query,
            self.API_NS,
            "invoiceDirection",
            "OUTBOUND"
        )

        if batch_index not in (None, ""):

            self._add(
                query,
                self.API_NS,
                "batchIndex",
                int(batch_index)
            )

        response = self._post(
            "queryInvoiceData",
            root
        )

        return self.parser.parse_invoice_data_response(
            self._serialize(response)
        )

    def test_connection(self):

        today = datetime.now(
            timezone.utc
        ).date().isoformat()

        self.query_invoice_digest(
            today,
            today,
            page=1
        )

        return True

    def query_invoices(
        self,
        date_from,
        date_to
    ):

        invoices = []
        seen = set()

        page = 1
        available_pages = None

        while True:

            if page > self.MAX_PAGES:
                raise RuntimeError(
                    "A NAV-lekérdezés túllépte "
                    "a megengedett oldalszámot."
                )

            response = self.query_invoice_digest(
                date_from,
                date_to,
                page
            )

            digest = self.parser.parse_digest_response(
                self._serialize(response)
            )

            if available_pages is None:

                available_pages = max(
                    1,
                    digest["available_pages"]
                )

                if available_pages > self.MAX_PAGES:
                    raise RuntimeError(
                        "Túl sok NAV-találati oldal."
                    )

            for item in digest["invoices"]:

                invoice_number = item[
                    "invoice_number"
                ]

                operation = item.get(
                    "invoice_operation",
                    ""
                )

                batch_index = item.get(
                    "batch_index"
                )

                key = (
                    invoice_number,
                    operation,
                    batch_index
                )

                if key in seen:
                    continue

                seen.add(key)

                if len(seen) > self.MAX_INVOICES:
                    raise RuntimeError(
                        "Túl sok számla a lekérdezésben."
                    )

                if operation not in ("CREATE", ""):
                    raise RuntimeError(
                        "Módosító vagy sztornó "
                        "számla található. "
                        "A biztonságos importhoz "
                        "külön feldolgozás szükséges. "
                        f"Számla: {invoice_number}"
                    )

                invoice = self.query_invoice_data(
                    invoice_number,
                    batch_index
                )

                invoice["transaction_id"] = (
                    item.get("transaction_id", "")
                )

                invoice["invoice_operation"] = (
                    operation
                )

                invoices.append(invoice)

            if page >= available_pages:
                break

            page += 1

        return invoices
