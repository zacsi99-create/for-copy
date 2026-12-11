from nav_online_invoice_service import NAVOnlineInvoiceService


class NAVApiClient:

    def __init__(
        self,
        technical_user,
        login_name,
        password,
        signature_key,
        exchange_key,
        tax_number,
        software_id,
        test_mode=False
    ):

        self.service = NAVOnlineInvoiceService(
            technical_user=technical_user,
            login_name=login_name,
            password=password,
            tax_number=tax_number,
            signature_key=signature_key,
            exchange_key=exchange_key,
            software_id=software_id,
            test_mode=test_mode
        )

    def test_connection(self):

        return self.service.test_connection()

    def query_invoices(
        self,
        date_from,
        date_to
    ):

        return self.service.query_invoices(
            date_from,
            date_to
        )
