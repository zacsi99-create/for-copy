class NAVApiClient:

    def __init__(
        self,
        technical_user,
        signature_key,
        exchange_key,
        login_name,
        password
    ):

        self.technical_user = technical_user
        self.signature_key = signature_key
        self.exchange_key = exchange_key
        self.login_name = login_name
        self.password = password

    def query_invoices(
        self,
        date_from,
        date_to
    ):

        raise NotImplementedError(
            "NAV API implementáció később"
        )
