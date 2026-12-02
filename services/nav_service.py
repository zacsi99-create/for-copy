from datetime import date


class NAVService:

    def test_connection(
        self,
        username,
        password,
        signature_key,
        exchange_key
    ):

        return {
            "success": True,
            "message": "NAV kapcsolat rendben"
        }


    def query_invoices(
        self,
        from_date: date,
        to_date: date
    ):

        return []
