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
            self.year_combo.addItem(str(year))

        self.calculate_button = QPushButton(
            "Számítás"
        )

        self.result_table = QTableWidget()

        self.result_table.setColumnCount(2)

        self.result_table.setHorizontalHeaderLabels([
            "Megnevezés",
            "Érték"
        ])

        layout = QVBoxLayout()

        form = QFormLayout()

        form.addRow(
            "Vállalkozó",
            self.taxpayer_combo
        )

        form.addRow(
            "Adóév",
            self.year_combo
        )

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

        taxpayer_id = (
            self.taxpayer_combo.currentData()
        )

        tax_year = int(
            self.year_combo.currentText()
        )

        try:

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
                    "Január",
                    f'{result["monthly_revenues"][1]:,.0f} Ft'
                ),

                (
                    "Február",
                    f'{result["monthly_revenues"][2]:,.0f} Ft'
                ),

                (
                    "Március",
                    f'{result["monthly_revenues"][3]:,.0f} Ft'
                ),

                (
                    "Április",
                    f'{result["monthly_revenues"][4]:,.0f} Ft'
                ),

                (
                    "Május",
                    f'{result["monthly_revenues"][5]:,.0f} Ft'
                ),

                (
                    "Június",
                    f'{result["monthly_revenues"][6]:,.0f} Ft'
                ),

                (
                    "Július",
                    f'{result["monthly_revenues"][7]:,.0f} Ft'
                ),

                (
                    "Augusztus",
                    f'{result["monthly_revenues"][8]:,.0f} Ft'
                ),

                (
                    "Szeptember",
                    f'{result["monthly_revenues"][9]:,.0f} Ft'
                ),

                (
                    "Október",
                    f'{result["monthly_revenues"][10]:,.0f} Ft'
                ),

                (
                    "November",
                    f'{result["monthly_revenues"][11]:,.0f} Ft'
                ),

                (
                    "December",
                    f'{result["monthly_revenues"][12]:,.0f} Ft'
                ),

                (
                    "Éves bevétel",
                    f'{result["annual_revenue"]:,.0f} Ft'
                ),

                (
                    "Jövedelemhányad",
                    f'{result["income_ratio"] * 100:.0f}%'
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
                    "Nyugdíjjárulék",
                    f'{result["pension_tax"]:,.0f} Ft'
                ),

                (
                    "Egészségbiztosítás",
                    f'{result["health_tax"]:,.0f} Ft'
                ),

                (
                    "Szocho",
                    f'{result["social_tax"]:,.0f} Ft'
                ),

                (
                    "SZJA",
                    f'{result["income_tax"]:,.0f} Ft'
                ),

                (
                    "Éves adókedvezmény",
                    f'{result["annual_tax_relief"]:,.0f} Ft'
                ),

                (
                    "Összes adó",
                    f'{result["total_tax"]:,.0f} Ft'
                ),

                (
                    "Nettó bevétel",
                    f'{result["net_income"]:,.0f} Ft'
            .setRowCount(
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
