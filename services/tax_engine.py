from models import TaxYearConfig


def get_income(
    revenue: float,
    cost_rate: int
):

    factors = {
        40: 0.60,
        80: 0.20,
        90: 0.10
    }

    return revenue * factors[cost_rate]


def get_taxable_income(
    income: float,
    config: TaxYearConfig
):

    return max(
        income -
        config.tax_free_income_limit,
        0
    )


def calculate_tb(
    taxable_income: float,
    config: TaxYearConfig
):

    return (
        taxable_income *
        config.tb_rate / 100
    )


def calculate_szocho(
    taxable_income: float,
    config: TaxYearConfig
):

    return (
        taxable_income *
        config.szocho_rate / 100
    )


def calculate_szja(
    taxable_income: float,
    config: TaxYearConfig
):

    return (
        taxable_income *
        config.szja_rate / 100
    )


def calculate_tax(
    revenue: float,
    cost_rate: int,
    config: TaxYearConfig
):

    income = get_income(
        revenue,
        cost_rate
    )

    taxable_income = (
        get_taxable_income(
            income,
            config
        )
    )

    tb = calculate_tb(
        taxable_income,
        config
    )

    szocho = calculate_szocho(
        taxable_income,
        config
    )

    szja = calculate_szja(
        taxable_income,
        config
    )

    return {
        "revenue": revenue,
        "income": income,
        "taxable_income":
            taxable_income,

        "tb":
            round(tb, 2),

        "szocho":
            round(szocho, 2),

        "szja":
            round(szja, 2)
    }
