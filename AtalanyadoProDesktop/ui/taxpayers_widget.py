from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QFormLayout,
    QLineEdit,
    QPushButton,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem
)

from database import get_connection


class TaxpayersWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.name_edit = QLineEdit()
        self.tax_number_edit = QLineEdit()

        self.save_button = QPushButton("Mentés")

        self.table = QTableWidget()

        self.table.setColumnCount(3)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Név",
            "Adószám"
        ])

        form = QFormLayout()

        form.addRow(
            "Név:",
            self.name_edit
        )

        form.addRow(
            "Adószám:",
            self.tax_number_edit
        )

        form.addRow(
            self.save_button
        )

        layout = QVBoxLayout()

        layout.addLayout(form)
        layout.addWidget(self.table)

        self.setLayout(layout)

        self.save_button.clicked.connect(
            self.save_taxpayer
        )

        self.load_taxpayers()

    def save_taxpayer(self):

        name = self.name_edit.text().strip()

        tax_number = self.tax_number_edit.text().strip()

        if not name:

            QMessageBox.warning(
                self,
                "Hiba",
                "A név kötelező."
            )

            return

        conn = get_connection()

        conn.execute(
            """
            INSERT INTO taxpayers
            (
                tax_number,
                name
            )
            VALUES
            (
                ?,
                ?
            )
            """,
            (
                tax_number,
                name
            )
        )

        conn.commit()
        conn.close()

        self.name_edit.clear()
        self.tax_number_edit.clear()

        self.load_taxpayers()

    def load_taxpayers(self):

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                id,
                name,
                tax_number
            FROM taxpayers
            ORDER BY name
            """
        ).fetchall()

        conn.close()

        self.table.setRowCount(
            len(rows)
        )

        for row_idx, row in enumerate(rows):

            self.table.setItem(
                row_idx,
                0,
                QTableWidgetItem(str(row["id"]))
            )

            self.table.setItem(
                row_idx,
                1,
                QTableWidgetItem(row["name"])
            )

            self.table.setItem(
                row_idx,
                2,
                QTableWidgetItem(
                    row["tax_number"] or ""
                )
            )
