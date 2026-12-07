def format_money(value):

    try:

        return (
            f"{value:,.0f}"
            .replace(",", " ")
        )

    except Exception:

        return "0"
