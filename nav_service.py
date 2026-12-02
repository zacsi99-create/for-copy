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

@app.get("/dashboard")
def dashboard(
    db: Session = Depends(get_db)
):

    invoices = db.query(
        Invoice
    ).count()

    revenues = db.query(
        Revenue
    ).all()

    total_revenue = sum(
        x.amount for x in revenues
    )

    return {
        "invoice_count": invoices,
        "total_revenue": total_revenue
    }
