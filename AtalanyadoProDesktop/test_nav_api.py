import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from nav_online_invoice_service import NAVOnlineInvoiceService


class TestNAVAPI(unittest.TestCase):

    def setUp(self):

        self.service = NAVOnlineInvoiceService(
            technical_user="TESTUSER",
            login_name="TESTLOGIN",
            password="TESTPASSWORD",
            tax_number="12345678",
            signature_key="TESTSIGNATURE",
            exchange_key="TESTEXCHANGE",
            software_id="123456789123456789",
            test_mode=True
        )

    def test_request_id(self):

        first = self.service._request_id()
        second = self.service._request_id()

        self.assertNotEqual(first, second)

        self.assertTrue(first.startswith("RID"))

    def test_password_hash(self):

        value = self.service._password_hash()

        self.assertEqual(len(value), 128)

        self.assertTrue(
            all(c in "0123456789ABCDEF" for c in value)
        )

    def test_request_signature(self):

        signature = self.service._request_signature(
            "RID123456789",
            "2026-01-01T12:00:00.000Z"
        )

        self.assertEqual(len(signature), 128)

    def test_xml_structure(self):

        root = self.service._build_request(
            "QueryInvoiceDigest"
        )

        xml = ET.tostring(root)

        parsed = ET.fromstring(xml)

        self.assertTrue(
            parsed.tag.endswith(
                "QueryInvoiceDigestRequest"
            )
        )

        self.assertIn(
            b"requestSignature",
            xml
        )

        self.assertIn(
            b"softwareId",
            xml
        )

    def test_success_response(self):

        xml = """
        <QueryInvoiceDigestResponse
          xmlns="http://schemas.nav.gov.hu/OSA/3.0/api"
          xmlns:common="http://schemas.nav.gov.hu/NTCA/1.0/common">
          <common:result>
            <common:funcCode>OK</common:funcCode>
          </common:result>
        </QueryInvoiceDigestResponse>
        """

        root = ET.fromstring(xml)

        self.service._check_response(root)

    def test_error_response(self):

        xml = """
        <QueryInvoiceDigestResponse
          xmlns="http://schemas.nav.gov.hu/OSA/3.0/api"
          xmlns:common="http://schemas.nav.gov.hu/NTCA/1.0/common">
          <common:result>
            <common:funcCode>ERROR</common:funcCode>
            <common:errorCode>TEST_ERROR</common:errorCode>
            <common:message>Test error</common:message>
          </common:result>
        </QueryInvoiceDigestResponse>
        """

        root = ET.fromstring(xml)

        with self.assertRaises(RuntimeError):
            self.service._check_response(root)

    @patch("requests.Session.post")
    def test_http_error(self, mock_post):

        mock_post.side_effect = Exception(
            "Simulated network error"
        )

        root = self.service._build_request(
            "QueryInvoiceDigest"
        )

        with self.assertRaises(Exception):
            self.service._post(
                "queryInvoiceDigest",
                root
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
