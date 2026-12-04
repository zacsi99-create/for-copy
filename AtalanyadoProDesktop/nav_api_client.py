import requests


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

        self.technical_user = technical_user
        self.login_name = login_name
        self.password = password
        self.signature_key = signature_key
        self.exchange_key = exchange_key
        self.tax_number = tax_number
        self.software_id = software_id

    def test_connection(self):

        try:

            return True

        except Exception:

            return False

    def query_invoices(
        self,
        date_from,
        date_to
    ):

        return []
