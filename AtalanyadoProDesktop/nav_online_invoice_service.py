import hashlib
import secrets
from datetime import datetime, timezone, date
from xml.etree import ElementTree as ET

import requests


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
            self.TEST_URL if test_mode
            else self.PROD_URL
        )

        self.session = requests.Session()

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

    def _request_signature(self, request_id, timestamp):

        compact_timestamp = (
            timestamp[:19]
            .replace("-", "")
            .replace(":", "")
            .replace("T", "")
        )

        raw = (
            request_id
            + compact_timestamp
            + self.signature_key
        )

        return hashlib.sha3_512(
            raw.encode("utf-8")
        ).hexdigest().upper()

    @staticmethod
    def _add(parent, namespace, name, value):

        node = ET.SubElement(
            parent,
            f"{{{namespace}}}{name}"
        )

        node.text = str(value)
        return node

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
                header, self.COMMON_NS, name, value
            )

        user = ET.SubElement(
            root,
            f"{{{self.COMMON_NS}}}user"
        )

        self._add(
            user, self.COMMON_NS,
            "login", self.login_name
        )

        password_hash = self._add(
            user, self.COMMON_NS,
            "passwordHash", self._password_hash()
        )
        password_hash.set("cryptoType", "SHA-512")

        self._add(
            user, self.COMMON_NS,
            "taxNumber", self.tax_number[:8]
        )

        signature = self._add(
            user, self.COMMON_NS,
            "requestSignature",
            self._request_signature(
                request_id, timestamp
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
                software, self.API_NS, name, value
            )

        return root

    @staticmethod
    def _local_name(element):
        return element.tag.rsplit("}", 1)[-1]

    @classmethod
    def _find_text(cls, root, name):

        for element in root.iter():
            if cls._local_name(element) == name:
                return (element.text or "").strip()

        return ""

    def _check_response(self, root):

        func_code = self._find_text(root, "funcCode")
        error_code = self._find_text(root, "errorCode")
        message = self._find_text(root, "message")

        if func_code != "OK":
            raise RuntimeError(
                f"NAV API-hiba: {error_code or func_code}. "
                f"{message or 'Nincs részletes hibaüzenet.'}"
            )

    def _post(self, operation, root):

        xml_data = ET.tostring(
            root,
            encoding="utf-8",
            xml_declaration=True
        )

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
                f"NAV hálózati vagy HTTP-hiba: {ex}"
            ) from ex

        try:
            result = ET.fromstring(response.content)

        except ET.ParseError as ex:
            raise RuntimeError(
                "A NAV válasza nem érvényes XML."
            ) from ex

        self._check_response(result)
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
                "Az oldalszám legalább 1."
            )

        root = self._build_request(
            "QueryInvoiceDigest"
        )

        self._add(
            root, self.API_NS, "page", page
        )

        self._add(
            root, self.API_NS,
            "invoiceDirection", "OUTBOUND"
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
            issue_date, self.API_NS,
            "dateFrom", date_from
        )

        self._add(
            issue_date, self.API_NS,
            "dateTo", date_to
        )

        return self._post(
            "queryInvoiceDigest", root
        )

    def test_connection(self):

        today = datetime.now(
            timezone.utc
        ).date().isoformat()

        response = self.query_invoice_digest(
            today, today
        )

        return response is not None

    def query_invoices(self, date_from, date_to):

        raise NotImplementedError(
            "A részletes számlaimport még nem aktív. "
            "A queryInvoiceData és a módosító számlák "
            "feldolgozása szükséges."
        )
