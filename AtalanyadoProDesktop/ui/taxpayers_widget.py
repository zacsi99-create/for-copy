from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLineEdit,
    QPushButton,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QComboBox,
    QCheckBox,
    QTextEdit
)

from database import get_connection


class TaxpayersWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.current_taxpayer_id = None

        self.name_edit = QLineEdit()
        self.tax_number_edit = QLineEdit()

        self.activity_name_edit = QLineEdit()
        self.activity_code_edit = QLineEdit()

        self.tax_mode_combo = QComboBox()
        self.tax_mode_combo.addItems([
            "Átalányadózó",
            "Vállalkozói SZJA"
        ])

        self.expense_ratio_combo = QComboBox()
        self.expense_ratio_combo.addItems([
            "40",
            "80",
            "90"
        ])

        self.vat_mode_combo = QComboBox()
        self.vat_mode_combo.addItems([
            "Alanyi mentes",
            "ÁFA körös"
        ])

        self.pensioner_check = QCheckBox(
            "Nyugdíjas"
        )

        self.insured_elsewhere_check = QCheckBox(
            "36 órás munkaviszony"
        )

        self.suspended_check = QCheckBox(
            "Szüneteltetett"
        )

        self.notes_edit = QTextEdit()

        self.new_button = QPushButton("Új")
        self.save_button = QPushButton("Mentés")
        self.delete_button = QPushButton("Törlés")

        self.table = QTableWidget()

        self.table.setColumnCount(6)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Név",
            "Adószám",
            "Költség %",
            "ÁFA",
            "Nyugdíjas"
        ])

        form = QFormLayout()

        form.addRow(
            "Név",
            self.name_edit
        )

        form.addRow(
            "Adószám",
            self.tax_number_edit
        )

        form.addRow(
            "Tevékenység",
            self.activity_name_edit
        )

        form.addRow(
            "ÖVTJ",
            self.activity_code_edit
        )

        form.addRow(
            "Adózási mód",
            self.tax_mode_combo
        )

        form.addRow(
            "Költséghányad",
            self.expense_ratio_combo
        )

        form.addRow(
            "ÁFA mód",
            self.vat_mode_combo
        )

        form.addRow(
            self.pensioner_check
        )

        form.addRow(
            self.insured_elsewhere_check
        )

        form.addRow(
            self.suspended_check
        )

        form.addRow(
            "Megjegyzés",
            self.notes_edit
        )

        buttons = QHBoxLayout()

        buttons.addWidget(
            self.new_button
        )

        buttons.addWidget(
            self.save_button
        )

        buttons.addWidget(
            self.delete_button
        )

        layout = QVBoxLayout()

        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(self.table)

        self.setLayout(layout)

        self.new_button.clicked.connect(
            self.new_taxpayer
        )

        self.save_button.clicked.connect(
            self.save_taxpayer
        )

        self.delete_button.clicked.connect(
            self.delete_taxpayer
        )

        self.table.cellClicked.connect(
            self.load_selected_taxpayer
        )

        self.load_taxpayers()

    def new_taxpayer(self):

        self.current_taxpayer_id = None

        self.name_edit.clear()
        self.tax_number_edit.clear()

        self.activity_name_edit.clear()
        self.activity_code_edit.clear()

        self.tax_mode_combo.setCurrentIndex(0)
        self.expense_ratio_combo.setCurrentIndex(0)
        self.vat_mode_combo.setCurrentIndex(0)

        self.pensioner_check.setChecked(False)
        self.insured_elsewhere_check.setChecked(False)
        self.suspended_check.setChecked(False)

        self.notes_edit.clear()

    def save_taxpayer(self):

        name = self.name_edit.text().strip()

        if not name:

            QMessageBox.warning(
                self,
                "Hiba",
                "A név kötelező."
            )

            return

        conn = get_connection()

        if self.current_taxpayer_id is None:

            conn.execute(
                """
                INSERT INTO taxpayers
                (
                    tax_number,
                    name,
                    activity_name,
                    activity_code,
                    tax_mode,
                    expense_ratio,
                    vat_mode,
                    pensioner,
                    insured_elsewhere,
                    suspended,
                    notes
                )
                VALUES
                (
                    ?,?,?,?,?,?,?,?,?,?,?
                )
                """,
                (
                    self.tax_number_edit.text().strip(),
                    self.name_edit.text().strip(),
                    self.activity_name_edit.text().strip(),
                    self.activity_code_edit.text().strip(),
                    self.tax_mode_combo.currentText(),
                    int(self.expense_ratio_combo.currentText()),
                    self.vat_mode_combo.currentText(),
                    1 if self.pensioner_check.isChecked() else 0,
                    1 if self.insured_elsewhere_check.isChecked() else 0,
                    1 if self.suspended_check.isChecked() else 0,
                    self.notes_edit.toPlainText()
                )
            )

        else:

            conn.execute(
                """
                UPDATE taxpayers
                SET
                    tax_number=?,
                    name=?,
                    activity_name=?,
                    activity_code=?,
                    tax_mode=?,
                    expense_ratio=?,
                    vat_mode=?,
                    pensioner=?,
                    insured_elsewhere=?,
                    suspended=?,
                    notes=?
                WHERE id=?
                """,
                (
                    self.tax_number_edit.text().strip(),
                    self.name_edit.text().strip(),
                    self.activity_name_edit.text().strip(),
                    self.activity_code_edit.text().strip(),
                    self.tax_mode_combo.currentText(),
                    int(self.expense_ratio_combo.currentText()),
                    self.vat_mode_combo.currentText(),
                    1 if self.pensioner_check.isChecked() else 0,
                    1 if self.insured_elsewhere_check.isChecked() else 0,
                    1 if self.suspended_check.isChecked() else 0,
                    self.notes_edit.toPlainText(),
                    self.current_taxpayer_id
                )
            )

        conn.commit()
        conn.close()

        self.load_taxpayers()

    def delete_taxpayer(self):

        if self.current_taxpayer_id is None:
            return

        conn = get_connection()

        conn.execute(
            """
            DELETE FROM taxpayers
            WHERE id = ?
            """,
            (
                self.current_taxpayer_id,
            )
        )

        conn.commit()
        conn.close()

        self.new_taxpayer()
        self.load_taxpayers()

    def load_taxpayers(self):

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                id,
                name,
                tax_number,
                expense_ratio,
                vat_mode,
                pensioner
            FROM taxpayers
            ORDER BY name
            """
        ).fetchall()

        conn.close()

        self.table.setRowCount(len(rows))

        for row_idx, row in enumerate(rows):

            self.table.setItem(
                row_idx,
                0,
                QTableWidgetItem(str(row["id"]))
            )

            self.table.setItem(
                row_idx,
                1,
                QTableWidgetItem(row["name"] or "")
            )

            self.table.setItem(
                row_idx,
                2,
                QTableWidgetItem(row["tax_number"] or "")
            )

            self.table.setItem(
                row_idx,
                3,
                QTableWidgetItem(str(row["expense_ratio"] or ""))
            )

            self.table.setItem(
                row_idx,
                4,
                QTableWidgetItem(row["vat_mode"] or "")
            )

            self.table.setItem(
                row_idx,
                5,
                QTableWidgetItem(
                    "Igen" if row["pensioner"] else "Nem"
                )
            )

    def load_selected_taxpayer(self, row, column):

        taxpayer_id = int(
            self.table.item(row, 0).text()
        )

        conn = get_connection()

        taxpayer = conn.execute(
            """
            SELECT *
            FROM taxpayers
            WHERE id = ?
            """,
            (
                taxpayer_id,
            )
        ).fetchone()

        conn.close()

        if taxpayer is None:
            return

        self.current_taxpayer_id = taxpayer_id

        self.name_edit.setText(
            taxpayer["name"] or ""
        )

        self.tax_number_edit.setText(
            taxpayer["tax_number"] or ""
        )

        self.activity_name_edit.setText(
            taxpayer["activity_name"] or ""
        )

        self.activity_code_edit.setText(
            taxpayer["activity_code"] or ""
        )

        self.tax_mode_combo.setCurrentText(
            taxpayer["tax_mode"] or "Átalányadózó"
        )

        self.expense_ratio_combo.setCurrentText(
            str(
                taxpayer["expense_ratio"] or 40
            )
        )

        self.vat_mode_combo.setCurrentText(
            taxpayer["vat_mode"] or "Alanyi mentes"
        )

        self.pensioner_check.setChecked(
            bool(taxpayer["pensioner"])
        )

        self.insured_elsewhere_check.setChecked(
            bool(taxpayer["insured_elsewhere"])
        )

        self.suspended_check.setChecked(
            bool(taxpayer["suspended"])
        )

        self.notes_edit.setPlainText(
            taxpayer["notes"] or ""
        )
