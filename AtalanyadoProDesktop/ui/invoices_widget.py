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
    QDoubleSpinBox,
    QTextEdit,
    QDateEdit
)

from PySide6.QtCore import QDate

from database import get_connection
from ui.main_window import MainWindow


class InvoicesWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.current_invoice_id = None

        self.partner_combo = QComboBox()

        self.invoice_number_edit = QLineEdit()

        self.invoice_date_edit = QDateEdit()
        self.invoice_date_edit.setCalendarPopup(True)
        self.invoice_date_edit.setDate(
            QDate.currentDate()
        )

        self.due_date_edit = QDateEdit()
        self.due_date_edit.setCalendarPopup(True)
        self.due_date_edit.setDate(
            QDate.currentDate()
        )

        self.gross_amount_edit = QDoubleSpinBox()
        self.gross_amount_edit.setRange(
            0,
            9999999999
        )
        self.gross_amount_edit.setDecimals(0)

        self.currency_combo = QComboBox()
        self.currency_combo.addItems([
            "HUF",
            "EUR",
            "USD"
        ])

        self.status_combo = QComboBox()
        self.status_combo.addItems([
            "Open",
            "Partially Paid",
            "Paid",
            "Cancelled"
        ])

        self.notes_edit = QTextEdit()

        self.new_button = QPushButton("Új")
        self.save_button = QPushButton("Mentés")
        self.delete_button = QPushButton("Törlés")
        self.refresh_button = QPushButton(
            "Frissítés"
        )

        self.table = QTableWidget()

        self.table.setColumnCount(7)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Számlaszám",
            "Partner",
            "Dátum",
            "Összeg",
            "Státusz",
            "Pénznem"
        ])

        form = QFormLayout()

        form.addRow(
            "Partner",
            self.partner_combo
        )

        form.addRow(
            "Számlaszám",
            self.invoice_number_edit
        )

        form.addRow(
            "Számla dátuma",
            self.invoice_date_edit
        )

        form.addRow(
            "Fizetési határidő",
            self.due_date_edit
        )

        form.addRow(
            "Bruttó összeg",
            self.gross_amount_edit
        )

        form.addRow(
            "Pénznem",
            self.currency_combo
        )

        form.addRow(
            "Státusz",
            self.status_combo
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

        buttons.addWidget(
            self.refresh_button
        )

        layout = QVBoxLayout()

        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(self.table)

        self.setLayout(layout)

        self.new_button.clicked.connect(
            self.new_invoice
        )

        self.save_button.clicked.connect(
            self.save_invoice
        )

        self.delete_button.clicked.connect(
            self.delete_invoice
        )

        self.refresh_button.clicked.connect(
            self.refresh_data
        )

        self.table.cellClicked.connect(
            self.load_selected_invoice
        )

        self.refresh_data()

    def get_taxpayer_id(self):

        return (
            MainWindow.get_current_taxpayer_id()
        )

    def refresh_data(self):

        self.load_partners()
        self.load_invoices()

    def load_partners(self):

        self.partner_combo.clear()

        taxpayer_id = (
            self.get_taxpayer_id()
        )

        if taxpayer_id is None:
            return

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                id,
                name
            FROM partners
            WHERE taxpayer_id = ?
            ORDER BY name
            """,
            (
                taxpayer_id,
            )
        ).fetchall()

        conn.close()

        for row in rows:

            self.partner_combo.addItem(
                row["name"],
                row["id"]
            )

    def new_invoice(self):

        self.current_invoice_id = None

        self.invoice_number_edit.clear()

        self.invoice_date_edit.setDate(
            QDate.currentDate()
        )

        self.due_date_edit.setDate(
            QDate.currentDate()
        )

        self.gross_amount_edit.setValue(0)

        self.currency_combo.setCurrentText(
            "HUF"
        )

        self.status_combo.setCurrentText(
            "Open"
        )

        self.notes_edit.clear()

    def save_invoice(self):

        taxpayer_id = (
            self.get_taxpayer_id()
        )

        if taxpayer_id is None:

            QMessageBox.warning(
                self,
                "Hiba",
                "Nincs aktív vállalkozó."
            )

            return

        if self.partner_combo.count() == 0:

            QMessageBox.warning(
                self,
                "Hiba",
                "Nincs partner."
            )

            return

        partner_id = (
            self.partner_combo.currentData()
        )

        conn = get_connection()

        if self.current_invoice_id is None:

            conn.execute(
                """
                INSERT INTO invoices
                (
                    taxpayer_id,
                    partner_id,
                    invoice_number,
                    invoice_date,
                    due_date,
                    gross_amount,
                    currency,
                    status,
                    notes
                )
                VALUES
                (
                    ?,?,?,?,?,?,?,?,?
                )
                """,
                (
                    taxpayer_id,
                    partner_id,
                    self.invoice_number_edit.text().strip(),
                    self.invoice_date_edit.date().toString(
                        "yyyy-MM-dd"
                    ),
                    self.due_date_edit.date().toString(
                        "yyyy-MM-dd"
                    ),
                    self.gross_amount_edit.value(),
                    self.currency_combo.currentText(),
                    self.status_combo.currentText(),
                    self.notes_edit.toPlainText()
                )
            )

        else:

            conn.execute(
                """
                UPDATE invoices
                SET
                    partner_id=?,
                    invoice_number=?,
                    invoice_date=?,
                    due_date=?,
                    gross_amount=?,
                    currency=?,
                    status=?,
                    notes=?
                WHERE id=?
                """,
                (
                    partner_id,
                    self.invoice_number_edit.text().strip(),
                    self.invoice_date_edit.date().toString(
                        "yyyy-MM-dd"
                    ),
                    self.due_date_edit.date().toString(
                        "yyyy-MM-dd"
                    ),
                    self.gross_amount_edit.value(),
                    self.currency_combo.currentText(),
                    self.status_combo.currentText(),
                    self.notes_edit.toPlainText(),
                    self.current_invoice_id
                )
            )

        conn.commit()
        conn.close()

        self.load_invoices()

    def delete_invoice(self):

        if self.current_invoice_id is None:
            return

        conn = get_connection()

        conn.execute(
            """
            DELETE FROM invoices
            WHERE id = ?
            """,
            (
                self.current_invoice_id,
            )
        )

        conn.commit()
        conn.close()

        self.new_invoice()
        self.load_invoices()

    def load_invoices(self):

        taxpayer_id = (
            self.get_taxpayer_id()
        )

        self.table.setRowCount(0)

        if taxpayer_id is None:
            return

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                i.id,
                i.invoice_number,
                p.name AS partner_name,
                i.invoice_date,
                i.gross_amount,
                i.status,
                i.currency
            FROM invoices i
            LEFT JOIN partners p
                ON i.partner_id = p.id
            WHERE i.taxpayer_id = ?
            ORDER BY i.invoice_date DESC
            """,
            (
                taxpayer_id,
            )
        ).fetchall()

        conn.close()

        self.table.setRowCount(
            len(rows)
        )

        for row_idx, row in enumerate(rows):

            values = [
                str(row["id"]),
                row["invoice_number"] or "",
                row["partner_name"] or "",
                row["invoice_date"] or "",
                f'{row["gross_amount"]:,.0f}',
                row["status"] or "",
                row["currency"] or ""
            ]

            for col_idx, value in enumerate(values):

                self.table.setItem(
                    row_idx,
                    col_idx,
                    QTableWidgetItem(value)
                )

        self.table.resizeColumnsToContents()

    def load_selected_invoice(
        self,
        row,
        column
    ):

        invoice_id = int(
            self.table.item(row, 0).text()
        )

        conn = get_connection()

        invoice = conn.execute(
            """
            SELECT *
            FROM invoices
            WHERE id = ?
            """,
            (
                invoice_id,
            )
        ).fetchone()

        conn.close()

        if invoice is None:
            return

        self.current_invoice_id = invoice_id

        partner_index = (
            self.partner_combo.findData(
                invoice["partner_id"]
            )
        )

        if partner_index >= 0:

            self.partner_combo.setCurrentIndex(
                partner_index
            )

        self.invoice_number_edit.setText(
            invoice["invoice_number"] or ""
        )

        self.invoice_date_edit.setDate(
            QDate.fromString(
                invoice["invoice_date"],
                "yyyy-MM-dd"
            )
        )

        self.due_date_edit.setDate(
            QDate.fromString(
                invoice["due_date"],
                "yyyy-MM-dd"
            )
        )

        self.gross_amount_edit.setValue(
            invoice["gross_amount"] or 0
        )

        self.currency_combo.setCurrentText(
            invoice["currency"] or "HUF"
        )

        self.status_combo.setCurrentText(
            invoice["status"] or "Open"
        )

        self.notes_edit.setPlainText(
            invoice["notes"] or ""
        )
