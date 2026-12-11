from nav_xml_validator import (
    NAVXMLValidator,
    NAVXMLValidationError
)

from nav_online_invoice_service import (
    NAVOnlineInvoiceService
)


def main():

    validator = NAVXMLValidator()

    service = NAVOnlineInvoiceService(
        technical_user="TEST",
        login_name="TEST",
        password="TEST",
        tax_number="12345678",
        signature_key="TEST",
        exchange_key="TEST",
        software_id="123456789123456789",
        test_mode=True
    )

    request = service._build_request(
        "QueryInvoiceDigest"
    )

    from xml.etree import ElementTree as ET

    xml = ET.tostring(
        request,
        encoding="utf-8",
        xml_declaration=True
    )

    try:
        validator.validate_api(xml)

        print("NAV XML: VALID")

    except NAVXMLValidationError as ex:
        print("NAV XML: INVALID")
        print(ex)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
