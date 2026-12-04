class NAVApiClient:

    def __init__(
        self,
        technical_user,
        login_name,
        password,
        signature_key,
        exchange_key
    ):

        self.technical_user = technical_user
        self.login_name = login_name
        self.password = password
        self.signature_key = signature_key
        self.exchange_key = exchange_key

    def test_connection(self):

        return True

    def query_invoices(
        self,
        date_from,
        date_to
    ):

        return []
