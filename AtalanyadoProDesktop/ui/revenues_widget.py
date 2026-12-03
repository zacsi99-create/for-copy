from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QDoubleSpinBox,
    QMessageBox
)

from database import get_connection


class RevenuesWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.taxpayer_combo = QComboBox()

        self.year_combo = QComboBox()

        for year in range(2025, 2036):
            self.year_combo.addItem(str(year))

        self.month_inputs = {}

        month_names = [
            "Január",
            "Február",
            "Március",
            "Április",
            "Május",
            "Június",
            "Július",
            "Augusztus",
            "Szeptember",
            "Október",
            "November",
            "December"
        ]

        form = QFormLayout()

        form.addRow(
            "Adózó",
            self.taxpayer_combo
        )

        form.addRow(
            "Év",
            self.year_combo
        )

        for idx, month_name in enumerate(month_names, start=1):

            spin = QDoubleSpinBox()

            spin.setRange(
                0,
                999999999
            )

            spin.setDecimals(0)

            spin.setSingleStep(10000)

            self.month_inputs[idx] = spin

            form.addRow(
                month_name,
                spin
            )

        self.total_label = QLabel(
            "Éves bevétel: 0 Ft"
        )

        self.load_button = QPushButton(
            "Betöltés"
        )

        self.save_button = QPushButton(
            "Mentés"
        )

        buttons = QHBoxLayout()

        buttons.addWidget(
            self.load_button
        )

        buttons.addWidget(
            self.save_button
        )

        layout = QVBoxLayout()

        layout.addLayout(form)
        layout.addWidget(self.total_label)
        layout.addLayout(buttons)

        self.setLayout(layout)

        self.load_button.clicked.connect(
            self.load_revenues
        )

        self.save_button.clicked.connect(
            self.save_revenues
        )

        self.taxpayer_combo.currentIndexChanged.connect(
            self.load_revenues
        )

        self.year_combo.currentIndexChanged.connect(
            self.load_revenues
        )

        for spin in self.month_inputs.values():
            spin.valueChanged.connect(
                self.calculate_total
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

        if rows:
            self.load_revenues()

    def calculate_total(self):

        total = 0

        for spin in self.month_inputs.values():
            total += spin.value()

        self.total_label.setText(
            f"Éves bevétel: {total:,.0f} Ft"
        )

    def load_revenues(self):

        if self.taxpayer_combo.count() == 0:
            return

        taxpayer_id = self.taxpayer_combo.currentData()

        tax_year = int(
            self.year_combo.currentText()
        )

        for spin in self.month_inputs.values():
            spin.blockSignals(True)
            spin.setValue(0)
            spin.blockSignals(False)

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                tax_month,
                revenue
            FROM monthly_revenues
            WHERE taxpayer_id = ?
            AND tax_year = ?
            """,
            (
                taxpayer_id,
                tax_year
            )
        ).fetchall()

        conn.close()

        for row in rows:

            month = row["tax_month"]

            if month in self.month_inputs:

                self.month_inputs[month].blockSignals(True)

                self.month_inputs[month].setValue(
                    row["revenue"] or 0
                )

                self.month_inputs[month].blockSignals(False)

        self.calculate_total()

    def save_revenues(self):

        if self.taxpayer_combo.count() == 0:

            QMessageBox.warning(
                self,
                "Hiba",
                "Nincs adózó rögzítve."
            )

            return

        taxpayer_id = self.taxpayer_combo.currentData()

        tax_year = int(
            self.year_combo.currentText()
        )

        conn = get_connection()

        conn.execute(
            """
            DELETE FROM monthly_revenues
            WHERE taxpayer_id = ?
            AND tax_year = ?
            """,
            (
                taxpayer_id,
                tax_year
            )
        )

        for month, spin in self.month_inputs.items():

            conn.execute(
                """
                INSERT INTO monthly_revenues
                (
                    taxpayer_id,
                    tax_year,
                    tax_month,
                    revenue
                )
                VALUES
                (
                    ?,
                    ?,
                    ?,
                    ?
                )
                """,
                (
                    taxpayer_id,
                    tax_year,
                    month,
                    spin.value()
                )
            )

        conn.commit()
        conn.close()

        QMessageBox.information(
            self,
            "Mentés",
            "Bevételek sikeresen mentve."
        )

        self.calculate_total()
