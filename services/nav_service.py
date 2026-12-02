class NavService:

    def test_connection(
        self,
        username,
        password,
        signature_key,
        exchange_key
    ):
        return {
            "success": True
        }

    def get_invoices(
        self,
        from_date,
        to_date
    ):
        return []
