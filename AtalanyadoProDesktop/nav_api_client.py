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
        software_id
    ):
        self.service = NAVOnlineInvoiceService(
            technical_user,
            login_name,
            password,
            tax_number,
            signature_key,
            exchange_key,
            software_id
        )

    def test_connection(self):
        raise NotImplementedError(
            "A valódi NAV-kapcsolatteszt még nincs "
            "implementálva. A korábbi pozitív "
            "eredmény nem igazolta a kapcsolatot."
        )

    def query_invoices(self, date_from, date_to):
        return self.service.query_invoices(
            date_from,
            date_to
        )
