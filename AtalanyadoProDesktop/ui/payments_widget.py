from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QComboBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QMessageBox,
    QLineEdit,
    QTextEdit,
    QDoubleSpinBox,
    QDateEdit
)

from PySide6.QtCore import QDate

from database import get_connection


class PaymentsWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.current_payment_id = None

        self.invoice_combo = QComboBox()

        self.payment_date_edit = QDateEdit()
        self.payment_date_edit.setCalendarPopup(True)
        self.payment_date_edit.setDate(
            QDate.currentDate()
        )

        self.statement_number_edit = QLineEdit()

        self.amount_edit = QDoubleSpinBox()
        self.amount_edit.setRange(
            0,
            999999999
        )
        self.amount_edit.setDecimals(0)

        self.payment_method_combo = QComboBox()
        self.payment_method_combo.addItems([
            "Bank",
            "Cash",
            "Card"
        ])

        self.notes_edit = QTextEdit()

        self.new_button = QPushButton("Új")
        self.save_button = QPushButton("Mentés")
        self.delete_button = QPushButton("Törlés")

        self.invoice_amount_label = QTableWidget()
        self.invoice_amount_label.setVisible(False)

        self.table = QTableWidget()

        self.table.setColumnCount(8)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Számla",
            "Dátum",
            "Kivonat",
            "Összeg",
            "Fizetés módja",
            "Vállalkozó",
            "Partner"
        ])

        form = QFormLayout()

        form.addRow(
            "Számla",
            self.invoice_combo
        )

        form.addRow(
            "Beérkezés dátuma",
            self.payment_date_edit
        )

        form.addRow(
            "Bankkivonat",
            self.statement_number_edit
        )

        form.addRow(
            "Beérkezett összeg",
            self.amount_edit
        )

        form.addRow(
            "Fizetési mód",
            self.payment_method_combo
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
            self.new_payment
        )

        self.save_button.clicked.connect(
            self.save_payment
        )

        self.delete_button.clicked.connect(
            self.delete_payment
        )

        self.table.cellClicked.connect(
            self.load_selected_payment
        )

        self.load_invoices()
        self.load_payments()

    def load_invoices(self):

        self.invoice_combo.clear()

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                id,
                invoice_number
            FROM invoices
            ORDER BY invoice_number
            """
        ).fetchall()

        conn.close()

        for row in rows:

            self.invoice_combo.addItem(
                row["invoice_number"],
                row["id"]
            )

    def new_payment(self):

        self.current_payment_id = None

        self.payment_date_edit.setDate(
            QDate.currentDate()
        )

        self.statement_number_edit.clear()

        self.amount_edit.setValue(0)

        self.payment_method_combo.setCurrentText(
            "Bank"
        )

        self.notes_edit.clear()

    def save_payment(self):

        if self.invoice_combo.count() == 0:

            QMessageBox.warning(
                self,
                "Hiba",
                "Nincs számla."
            )

            return

        invoice_id = self.invoice_combo.currentData()

        conn = get_connection()

        invoice = conn.execute(
            """
            SELECT
                taxpayer_id
            FROM invoices
            WHERE id = ?
            """,
            (
                invoice_id,
            )
        ).fetchone()

        taxpayer_id = invoice["taxpayer_id"]

        if self.current_payment_id is None:

            conn.execute(
                """
                INSERT INTO invoice_payments
                (
                    invoice_id,
                    taxpayer_id,
                    payment_date,
                    statement_number,
                    amount,
                    payment_method,
                    notes
                )
                VALUES
                (
                    ?,?,?,?,?,?,?
                )
                """,
                (
                    invoice_id,
                    taxpayer_id,
                    self.payment_date_edit.date().toString(
                        "yyyy-MM-dd"
                    ),
                    self.statement_number_edit.text().strip(),
                    self.amount_edit.value(),
                    self.payment_method_combo.currentText(),
                    self.notes_edit.toPlainText()
                )
            )

        else:

            conn.execute(
                """
                UPDATE invoice_payments
                SET
                    invoice_id=?,
                    taxpayer_id=?,
                    payment_date=?,
                    statement_number=?,
                    amount=?,
                    payment_method=?,
                    notes=?
                WHERE id=?
                """,
                (
                    invoice_id,
                    taxpayer_id,
                    self.payment_date_edit.date().toString(
                        "yyyy-MM-dd"
                    ),
                    self.statement_number_edit.text().strip(),
                    self.amount_edit.value(),
                    self.payment_method_combo.currentText(),
                    self.notes_edit.toPlainText(),
                    self.current_payment_id
                )
            )

        conn.commit()
        conn.close()

        self.load_payments()

    def delete_payment(self):

        if self.current_payment_id is None:
            return

        conn = get_connection()

        conn.execute(
            """
            DELETE FROM invoice_payments
            WHERE id = ?
            """,
            (
                self.current_payment_id,
            )
        )

        conn.commit()
        conn.close()

        self.new_payment()
        self.load_payments()

    def load_payments(self):

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                p.id,
                i.invoice_number,
                p.payment_date,
                p.statement_number,
                p.amount,
                p.payment_method,
                t.name as taxpayer_name,
                i.partner_name
            FROM invoice_payments p
            JOIN invoices i
                ON p.invoice_id = i.id
            JOIN taxpayers t
                ON p.taxpayer_id = t.id
            ORDER BY p.payment_date DESC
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
                QTableWidgetItem(
                    str(row["id"])
                )
            )

            self.table.setItem(
                row_idx,
                1,
                QTableWidgetItem(
                    row["invoice_number"] or ""
                )
            )

            self.table.setItem(
                row_idx,
                2,
                QTableWidgetItem(
                    row["payment_date"] or ""
                )
            )

            self.table.setItem(
                row_idx,
                3,
                QTableWidgetItem(
                    row["statement_number"] or ""
                )
            )

            self.table.setItem(
                row_idx,
                4,
                QTableWidgetItem(
                    f'{row["amount"]:,.0f}'
                )
            )

            self.table.setItem(
                row_idx,
                5,
                QTableWidgetItem(
                    row["payment_method"] or ""
                )
            )

            self.table.setItem(
                row_idx,
                6,
                QTableWidgetItem(
                    row["taxpayer_name"] or ""
                )
            )

            self.table.setItem(
                row_idx,
                7,
                QTableWidgetItem(
                    row["partner_name"] or ""
                )
            )

    def load_selected_payment(self, row, column):

        payment_id = int(
            self.table.item(row, 0).text()
        )

        conn = get_connection()

        payment = conn.execute(
            """
            SELECT *
            FROM invoice_payments
            WHERE id = ?
            """,
            (
                payment_id,
            )
        ).fetchone()

        conn.close()

        if payment is None:
            return

        self.current_payment_id = payment_id

        index = self.invoice_combo.findData(
            payment["invoice_id"]
        )

        if index >= 0:
            self.invoice_combo.setCurrentIndex(
                index
            )

        self.payment_date_edit.setDate(
            QDate.fromString(
                payment["payment_date"],
                "yyyy-MM-dd"
            )
        )

        self.statement_number_edit.setText(
            payment["statement_number"] or ""
        )

        self.amount_edit.setValue(
            payment["amount"] or 0
        )

        self.payment_method_combo.setCurrentText(
            payment["payment_method"] or "Bank"
        )

        self.notes_edit.setPlainText(
            payment["notes"] or ""
        )
