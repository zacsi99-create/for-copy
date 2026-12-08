from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QFormLayout,
    QPushButton,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QMessageBox
)

from tax_engine import TaxEngine
from ui.main_window import MainWindow


def format_money(value):

    return (
        f"{value:,.0f}"
        .replace(",", " ")
    )


class CalculatorWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.year_combo = QComboBox()

        for year in range(2025, 2036):
            self.year_combo.addItem(
                str(year)
            )

        self.calculate_button = QPushButton(
            "Számítás"
        )

        self.result_table = QTableWidget()

        self.result_table.setColumnCount(2)

        self.result_table.setHorizontalHeaderLabels([
            "Megnevezés",
            "Érték"
        ])

        form = QFormLayout()

        form.addRow(
            "Adóév",
            self.year_combo
        )

        layout = QVBoxLayout()

        layout.addLayout(form)

        layout.addWidget(
            self.calculate_button
        )

        layout.addWidget(
            self.result_table
        )

        self.setLayout(layout)

        self.calculate_button.clicked.connect(
            self.calculate
        )

    def calculate(self):

        taxpayer_id = (
            MainWindow.get_current_taxpayer_id()
        )

        if taxpayer_id is None:

            QMessageBox.warning(
                self,
                "Hiba",
                "Nincs kiválasztott vállalkozó."
            )

            return

        try:

            tax_year = int(
                self.year_combo.currentText()
            )

            result = TaxEngine(
                taxpayer_id,
                tax_year
            ).calculate()

            rows = [

                (
                    "Vállalkozó",
                    result["taxpayer_name"]
                ),

                (
                    "Adóév",
                    str(
                        result["tax_year"]
                    )
                ),

                (
                    "Költséghányad",
                    f'{result["expense_ratio"]}%'
                ),

                (
                    "ÁFA mód",
                    result["vat_mode"]
                ),

                (
                    "Gyermekek száma",
                    str(
                        result[
                            "children_count"
                        ]
                    )
                ),

                (
                    "Kedvezményezett gyermekek",
                    str(
                        result[
                            "eligible_children_count"
                        ]
                    )
                ),

                (
                    "Éves bevétel",
                    f'{format_money(result["annual_revenue"])} Ft'
                ),

                (
                    "Jövedelemhányad",
                    f'{result["income_ratio"] * 100:.0f}%'
                ),

                (
                    "Jövedelem alap",
                    f'{format_money(result["income_base"])} Ft'
                ),

                (
                    "Adómentes keret",
                    f'{format_money(result["exempt_limit"])} Ft'
                ),

                (
                    "Adóköteles jövedelem",
                    f'{format_money(result["taxable_income"])} Ft'
                ),

                (
                    "TB alap",
                    f'{format_money(result["tb_base"])} Ft'
                ),

                (
                    "Szocho alap",
                    f'{format_money(result["social_base"])} Ft'
                ),

                (
                    "TB járulék",
                    f'{format_money(result["tb_tax"])} Ft'
                ),

                (
                    "Szocho",
                    f'{format_money(result["social_tax"])} Ft'
                ),

                (
                    "Bruttó SZJA",
                    f'{format_money(result["gross_income_tax"])} Ft'
                ),

                (
                    "Adójóváírás",
                    f'{format_money(result["tax_credit"])} Ft'
                ),

                (
                    "Családi kedvezmény",
                    f'{format_money(result["annual_family_allowance"])} Ft'
                ),

                (
                    "25 év alatti kedvezmény",
                    f'{format_money(result["annual_young_under_25_allowance"])} Ft'
                ),

                (
                    "30 év alatti anya kedvezménye",
                    f'{format_money(result["annual_mother_under_30_allowance"])} Ft'
                ),

                (
                    "Személyi kedvezmény",
                    f'{format_money(result["annual_personal_allowance"])} Ft'
                ),

                (
                    "Fizetendő SZJA",
                    f'{format_money(result["income_tax"])} Ft'
                ),

                (
                    "Összes adó",
                    f'{format_money(result["total_tax"])} Ft'
                ),

                (
                    "Nettó bevétel",
                    f'{format_money(result["net_income"])} Ft'
                )

            ]

            self.result_table.setRowCount(
                len(rows)
            )

            for row_idx, row in enumerate(rows):

                self.result_table.setItem(
                    row_idx,
                    0,
                    QTableWidgetItem(
                        row[0]
                    )
                )

                self.result_table.setItem(
                    row_idx,
                    1,
                    QTableWidgetItem(
                        row[1]
                    )
                )

            self.result_table.resizeColumnsToContents()

        except Exception as ex:

            QMessageBox.critical(
                self,
                "Számítási hiba",
                str(ex)
            )
