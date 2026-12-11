import hashlib
import re
import secrets
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

import requests

from nav_xml_validator import (
    NAVXMLValidator,
    NAVXMLValidationError
)


class NAVOnlineInvoiceService:

    API_NS = "http://schemas.nav.gov.hu/OSA/3.0/api"
    COMMON_NS = "http://schemas.nav.gov.hu/NTCA/1.0/common"

    BASE_URL = (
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
            self.TEST_URL
            if test_mode
            else self.BASE_URL
        )

        self.session = requests.Session()
        self.validator = NAVXMLValidator()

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

        timestamp_part = re.sub(
            r"[^0-9]",
            "",
            timestamp
        )[:14]

        raw = (
            request_id
            + timestamp_part
            + self.signature_key
        )

        return hashlib.sha3_512(
            raw.encode("utf-8")
        ).hexdigest().upper()

    def _add_text(
        self,
        parent,
        namespace,
        name,
        value
    ):

        element = ET.SubElement(
            parent,
            f"{{{namespace}}}{name}"
        )

        element.text = str(value)

        return element

    def _build_request(self, operation):

        ET.register_namespace("", self.API_NS)
        ET.register_namespace(
            "common",
            self.COMMON_NS
        )

        request_id = self._request_id()
        timestamp = self._timestamp()

        root = ET.Element(
            f"{{{self.API_NS}}}{operation}Request"
        )

        header = ET.SubElement(
            root,
            f"{{{self.COMMON_NS}}}header"
        )

        for name, value in [
            ("requestId", request_id),
            ("timestamp", timestamp),
            ("requestVersion", "3.0"),
            ("headerVersion", "1.0")
        ]:
            self._add_text(
                header,
                self.COMMON_NS,
                name,
                value
            )

        user = ET.SubElement(
            root,
            f"{{{self.COMMON_NS}}}user"
        )

        self._add_text(
            user,
            self.COMMON_NS,
            "login",
            self.login_name
        )

        password_hash = self._add_text(
            user,
            self.COMMON_NS,
            "passwordHash",
            self._password_hash()
        )

        password_hash.set(
            "cryptoType",
            "SHA-512"
        )

        self._add_text(
            user,
            self.COMMON_NS,
            "taxNumber",
            self.tax_number[:8]
        )

        signature = self._add_text(
            user,
            self.COMMON_NS,
            "requestSignature",
            self._request_signature(
                request_id,
                timestamp
            )
        )

        signature.set(
            "cryptoType",
            "SHA3-512"
        )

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
            self._add_text(
                software,
                self.API_NS,
                name,
                value
            )

        return root

    def _serialize(self, root):

        return ET.tostring(
            root,
            encoding="utf-8",
            xml_declaration=True
        )

    def _validate_request(self, xml_data):

        try:
            self.validator.validate_api(
                xml_data
            )

        except NAVXMLValidationError as ex:
            raise RuntimeError(
                "A NAV-kérés XML-sémahibás. "
                "A kérés nem lett elküldve.\n"
                + str(ex)
            ) from ex

    def _post(self, operation, root):

        xml_data = self._serialize(root)

        # Kötelező XSD-validálás küldés előtt.
        self._validate_request(xml_data)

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
                "NAV hálózati vagy HTTP-hiba: "
                f"{type(ex).__name__}"
            ) from ex

        try:
            root = ET.fromstring(
                response.content
            )

        except ET.ParseError as ex:
            raise RuntimeError(
                "A NAV válasza nem feldolgozható XML."
            ) from ex

        self._check_response(root)

        return root

    def _find_text(self, root, name):

        for element in root.iter():

            local_name = element.tag.split("}")[-1]

            if local_name == name:
                return (element.text or "").strip()

        return ""

    def _check_response(self, root):

        func_code = self._find_text(
            root,
            "funcCode"
        )

        error_code = self._find_text(
            root,
            "errorCode"
        )

        message = self._find_text(
            root,
            "message"
        )

        if func_code != "OK":

            raise RuntimeError(
                "NAV API-hiba. "
                f"Kód: {error_code or func_code}. "
                f"Üzenet: {message or 'Nincs részlet.'}"
            )

    def query_invoice_digest(
        self,
        date_from,
        date_to,
        page=1
    ):

        if date_from > date_to:
            raise ValueError(
                "Az import kezdődátuma nem lehet "
                "későbbi a záródátumnál."
            )

        if page < 1:
            raise ValueError(
                "Az oldalszám legalább 1."
            )

        root = self._build_request(
            "QueryInvoiceDigest"
        )

        self._add_text(
            root,
            self.API_NS,
            "page",
            page
        )

        self._add_text(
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

        self._add_text(
            issue_date,
            self.API_NS,
            "dateFrom",
            date_from
        )

        self._add_text(
            issue_date,
            self.API_NS,
            "dateTo",
            date_to
        )

        return self._post(
            "queryInvoiceDigest",
            root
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

        raise NotImplementedError(
            "A teljes NAV-számlaimport még "
            "nincs engedélyezve. "
            "A queryInvoiceData feldolgozását "
            "és a módosító számlák kezelését "
            "előbb véglegesíteni kell."
        )
