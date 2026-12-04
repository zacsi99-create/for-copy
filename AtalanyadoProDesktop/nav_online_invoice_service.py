from datetime import datetime
import hashlib
import base64
import uuid

import requests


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

        raw = (
            request_id +
            timestamp.replace(
                "-",
                ""
            ).replace(
                ":",
                ""
            ).replace(
                "T",
                ""
            ).replace(
                ".000Z",
                ""
            ) +
            self.signature_key
        )

        return hashlib.sha3_512(
            raw.encode("utf-8")
        ).hexdigest().upper()

    def build_query_invoice_digest_xml(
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

        xml = f"""
<QueryInvoiceDigestRequest
 xmlns="http://schemas.nav.gov.hu/OSA/3.0/api">

    <header>
        <requestId>{request_id}</requestId>
        <timestamp>{timestamp}</timestamp>
        <requestVersion>3.0</requestVersion>
        <headerVersion>1.0</headerVersion>
    </header>

    <user>
        <login>{self.login_name}</login>

        <passwordHash
            cryptoType="SHA-512">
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
            support@atalanyadopro.hu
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
        return xml

    def query_invoice_digest(
        self,
        date_from,
        date_to
    ):

        xml = (
            self.build_query_invoice_digest_xml(
                date_from,
                date_to
            )
        )

        response = requests.post(
            f"{self.BASE_URL}/queryInvoiceDigest",
            data=xml.encode("utf-8"),
            headers={
                "Content-Type":
                "application/xml"
            },
            timeout=60
        )

        return response.text

    def test_connection(self):

        try:

            self.build_query_invoice_digest_xml(
                "2026-01-01",
                "2026-01-02"
            )

            return True

        except Exception:

            return False
