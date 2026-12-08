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

from database import get_connection
from tax_engine import TaxEngine


class CalculatorWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.taxpayer_combo = QComboBox()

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
            "Vállalkozó",
            self.taxpayer_combo
        )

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

        self.load_taxpayers()

    def load_taxpayers(self):

        self.taxpayer_combo.clear()

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                id,
                name
            FROM taxpayers
            ORDER BY name
            """
        ).fetchall()

        conn.close()

        for row in rows:

            self.taxpayer_combo.addItem(
                row["name"],
                row["id"]
            )

    def calculate(self):

        if self.taxpayer_combo.count() == 0:

            QMessageBox.warning(
                self,
                "Hiba",
                "Nincs vállalkozó."
            )

            return

        try:

            taxpayer_id = (
                self.taxpayer_combo.currentData()
            )

            tax_year = int(
                self.year_combo.currentText()
            )

            engine = TaxEngine(
                taxpayer_id,
                tax_year
            )

            result = engine.calculate()

            rows = [

                (
                    "Vállalkozó",
                    result["taxpayer_name"]
                ),

                (
                    "Adóév",
                    str(result["tax_year"])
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
                        result["children_count"]
                    )
                ),

                (
                    "Kedvezményezett gyermek",
                    str(
                        result[
                            "eligible_children_count"
                        ]
                    )
                ),

                (
                    "Éves bevétel",
                    f'{result["annual_revenue"]:,.0f} Ft'
                ),

                (
                    "Jövedelem alap",
                    f'{result["income_base"]:,.0f} Ft'
                ),

                (
                    "Adómentes keret",
                    f'{result["exempt_limit"]:,.0f} Ft'
                ),

                (
                    "Adóköteles jövedelem",
                    f'{result["taxable_income"]:,.0f} Ft'
                ),

                (
                    "TB járulék",
                    f'{result["tb_tax"]:,.0f} Ft'
                ),

                (
                    "Szocho",
                    f'{result["social_tax"]:,.0f} Ft'
                ),

                (
                    "Bruttó SZJA",
                    f'{result["gross_income_tax"]:,.0f} Ft'
                ),

                (
                    "Adójóváírás",
                    f'{result["tax_credit"]:,.0f} Ft'
                ),

                (
                    "Éves családi kedvezmény",
                    f'{result["annual_family_allowance"]:,.0f} Ft'
                ),

                (
                    "Fizetendő SZJA",
                    f'{result["income_tax"]:,.0f} Ft'
                ),

                (
                    "Összes adó",
                    f'{result["total_tax"]:,.0f} Ft'
                ),

                (
                    "Nettó bevétel",
                    f'{result["net_income"]:,.0f} Ft'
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
                "Hiba",
                str(ex)
            )
