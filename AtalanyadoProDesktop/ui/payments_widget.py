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
    QDateEdit,
    QLabel
)

from PySide6.QtCore import QDate

from database import get_connection
from ui.main_window import MainWindow


class PaymentsWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.current_payment_id = None

        self.invoice_combo = QComboBox()

        self.invoice_total_label = QLabel(
            "Számla összege: 0 Ft"
        )

        self.paid_amount_label = QLabel(
            "Kifizetve: 0 Ft"
        )

        self.remaining_amount_label = QLabel(
            "Hátralék: 0 Ft"
        )

        self.payment_date_edit = QDateEdit()
        self.payment_date_edit.setCalendarPopup(True)
        self.payment_date_edit.setDate(
            QDate.currentDate()
        )

        self.statement_number_edit = QLineEdit()

        self.statement_date_edit = QDateEdit()
        self.statement_date_edit.setCalendarPopup(True)
        self.statement_date_edit.setDate(
            QDate.currentDate()
        )

        self.amount_edit = QDoubleSpinBox()
        self.amount_edit.setRange(
            0,
            9999999999
        )
        self.amount_edit.setDecimals(0)

        self.notes_edit = QTextEdit()

        self.new_button = QPushButton("Új")
        self.save_button = QPushButton("Mentés")
        self.delete_button = QPushButton("Törlés")
        self.refresh_button = QPushButton(
            "Frissítés"
        )

        self.table = QTableWidget()

        self.table.setColumnCount(8)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Számla",
            "Beérkezés",
            "Összeg",
            "Kivonat",
            "Kivonat dátum",
            "Partner",
            "Státusz"
        ])

        form = QFormLayout()

        form.addRow(
            "Számla",
            self.invoice_combo
        )

        form.addRow(
            self.invoice_total_label
        )

        form.addRow(
            self.paid_amount_label
        )

        form.addRow(
            self.remaining_amount_label
        )

        form.addRow(
            "Beérkezés dátuma",
            self.payment_date_edit
        )

        form.addRow(
            "Kivonat sorszám",
            self.statement_number_edit
        )

        form.addRow(
            "Kivonat dátuma",
            self.statement_date_edit
        )

        form.addRow(
            "Összeg",
            self.amount_edit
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
            self.new_payment
        )

        self.save_button.clicked.connect(
            self.save_payment
        )

        self.delete_button.clicked.connect(
            self.delete_payment
        )

        self.refresh_button.clicked.connect(
            self.refresh_data
        )

        self.table.cellClicked.connect(
            self.load_selected_payment
        )

        self.invoice_combo.currentIndexChanged.connect(
            self.refresh_balance
        )

        self.refresh_data()

    def get_taxpayer_id(self):

        return (
            MainWindow.get_current_taxpayer_id()
        )

    def refresh_data(self):

        self.load_invoices()
        self.load_payments()

    def load_invoices(self):

        self.invoice_combo.clear()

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
                invoice_number
            FROM invoices
            WHERE taxpayer_id = ?
            ORDER BY invoice_number
            """,
            (
                taxpayer_id,
            )
        ).fetchall()

        conn.close()

        for row in rows:

            self.invoice_combo.addItem(
                row["invoice_number"],
                row["id"]
            )

        self.refresh_balance()

    def refresh_balance(self):

        if self.invoice_combo.count() == 0:
            return

        invoice_id = (
            self.invoice_combo.currentData()
        )

        conn = get_connection()

        invoice = conn.execute(
            """
            SELECT gross_amount
            FROM invoices
            WHERE id = ?
            """,
            (
                invoice_id,
            )
        ).fetchone()

        paid = conn.execute(
            """
            SELECT
                COALESCE(
                    SUM(amount),
                    0
                ) total_paid
            FROM invoice_payments
            WHERE invoice_id = ?
            """,
            (
                invoice_id,
            )
        ).fetchone()

        conn.close()

        gross_amount = (
            invoice["gross_amount"]
            if invoice else 0
        )

        paid_amount = (
            paid["total_paid"]
            if paid else 0
        )

        remaining_amount = (
            gross_amount -
            paid_amount
        )

        self.invoice_total_label.setText(
            f"Számla összege: {gross_amount:,.0f} Ft"
        )

        self.paid_amount_label.setText(
            f"Kifizetve: {paid_amount:,.0f} Ft"
        )

        self.remaining_amount_label.setText(
            f"Hátralék: {remaining_amount:,.0f} Ft"
        )

    def update_invoice_status(
        self,
        invoice_id
    ):

        conn = get_connection()

        invoice = conn.execute(
            """
            SELECT gross_amount
            FROM invoices
            WHERE id = ?
            """,
            (
                invoice_id,
            )
        ).fetchone()

        paid = conn.execute(
            """
            SELECT
                COALESCE(
                    SUM(amount),
                    0
                ) total_paid
            FROM invoice_payments
            WHERE invoice_id = ?
            """,
            (
                invoice_id,
            )
        ).fetchone()

        gross_amount = (
            invoice["gross_amount"]
            if invoice else 0
        )

        total_paid = (
            paid["total_paid"]
            if paid else 0
        )

        if total_paid <= 0:

            status = "Open"

        elif total_paid < gross_amount:

            status = "Partially Paid"

        else:

            status = "Paid"

        conn.execute(
            """
            UPDATE invoices
            SET status = ?
            WHERE id = ?
            """,
            (
                status,
                invoice_id
            )
        )

        conn.commit()
        conn.close()

    def new_payment(self):

        self.current_payment_id = None

        self.payment_date_edit.setDate(
            QDate.currentDate()
        )

        self.statement_date_edit.setDate(
            QDate.currentDate()
        )

        self.statement_number_edit.clear()

        self.amount_edit.setValue(0)

        self.notes_edit.clear()

    def save_payment(self):

        if self.invoice_combo.count() == 0:
            return

        invoice_id = (
            self.invoice_combo.currentData()
        )

        conn = get_connection()

        invoice = conn.execute(
            """
            SELECT gross_amount
            FROM invoices
            WHERE id = ?
            """,
            (
                invoice_id,
            )
        ).fetchone()

        paid = conn.execute(
            """
            SELECT
                COALESCE(
                    SUM(amount),
                    0
                ) total_paid
            FROM invoice_payments
            WHERE invoice_id = ?
            """,
            (
                invoice_id,
            )
        ).fetchone()

        gross_amount = (
            invoice["gross_amount"]
        )

        already_paid = (
            paid["total_paid"]
        )

        if self.current_payment_id:

            current = conn.execute(
                """
                SELECT amount
                FROM invoice_payments
                WHERE id = ?
                """,
                (
                    self.current_payment_id,
                )
            ).fetchone()

            already_paid -= (
                current["amount"]
            )

        new_amount = (
            self.amount_edit.value()
        )

        if (
            already_paid +
            new_amount
        ) > gross_amount:

            conn.close()

            QMessageBox.warning(
                self,
                "Hiba",
                "A számla túlfizetésre kerülne."
            )

            return

        if self.current_payment_id is None:

            conn.execute(
                """
                INSERT INTO invoice_payments
                (
                    invoice_id,
                    payment_date,
                    amount,
                    statement_number,
                    statement_date,
                    notes
                )
                VALUES
                (
                    ?,?,?,?,?,?
                )
                """,
                (
                    invoice_id,
                    self.payment_date_edit.date().toString(
                        "yyyy-MM-dd"
                    ),
                    new_amount,
                    self.statement_number_edit.text(),
                    self.statement_date_edit.date().toString(
                        "yyyy-MM-dd"
                    ),
                    self.notes_edit.toPlainText()
                )
            )

        else:

            conn.execute(
                """
                UPDATE invoice_payments
                SET
                    invoice_id=?,
                    payment_date=?,
                    amount=?,
                    statement_number=?,
                    statement_date=?,
                    notes=?
                WHERE id=?
                """,
                (
                    invoice_id,
                    self.payment_date_edit.date().toString(
                        "yyyy-MM-dd"
                    ),
                    new_amount,
                    self.statement_number_edit.text(),
                    self.statement_date_edit.date().toString(
                        "yyyy-MM-dd"
                    ),
                    self.notes_edit.toPlainText(),
                    self.current_payment_id
                )
            )

        conn.commit()
        conn.close()

        self.update_invoice_status(
            invoice_id
        )

        self.refresh_balance()
        self.load_payments()

    def delete_payment(self):

        if self.current_payment_id is None:
            return

        invoice_id = (
            self.invoice_combo.currentData()
        )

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

        self.update_invoice_status(
            invoice_id
        )

        self.new_payment()

        self.refresh_balance()
        self.load_payments()

    def load_payments(self):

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
                p.id,
                i.invoice_number,
                p.payment_date,
                p.amount,
                p.statement_number,
                p.statement_date,
                pr.name AS partner_name,
                i.status
            FROM invoice_payments p
            JOIN invoices i
                ON p.invoice_id = i.id
            LEFT JOIN partners pr
                ON i.partner_id = pr.id
            WHERE i.taxpayer_id = ?
            ORDER BY p.payment_date DESC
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
                row["payment_date"] or "",
                f'{row["amount"]:,.0f}',
                row["statement_number"] or "",
                row["statement_date"] or "",
                row["partner_name"] or "",
                row["status"] or ""
            ]

            for col_idx, value in enumerate(values):

                self.table.setItem(
                    row_idx,
                    col_idx,
                    QTableWidgetItem(value)
                )

        self.table.resizeColumnsToContents()

    def load_selected_payment(
        self,
        row,
        column
    ):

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

        invoice_index = (
            self.invoice_combo.findData(
                payment["invoice_id"]
            )
        )

        if invoice_index >= 0:

            self.invoice_combo.setCurrentIndex(
                invoice_index
            )

        self.payment_date_edit.setDate(
            QDate.fromString(
                payment["payment_date"],
                "yyyy-MM-dd"
            )
        )

        self.statement_date_edit.setDate(
            QDate.fromString(
                payment["statement_date"],
                "yyyy-MM-dd"
            )
        )

        self.amount_edit.setValue(
            payment["amount"] or 0
        )

        self.statement_number_edit.setText(
            payment["statement_number"] or ""
        )

        self.notes_edit.setPlainText(
            payment["notes"] or ""
        )

        self.refresh_balance()
