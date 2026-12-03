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


class InvoicesWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.current_invoice_id = None

        self.taxpayer_combo = QComboBox()

        self.invoice_number_edit = QLineEdit()

        self.partner_edit = QLineEdit()

        self.invoice_date_edit = QDateEdit()
        self.invoice_date_edit.setCalendarPopup(True)
        self.invoice_date_edit.setDate(QDate.currentDate())

        self.due_date_edit = QDateEdit()
        self.due_date_edit.setCalendarPopup(True)
        self.due_date_edit.setDate(QDate.currentDate())

        self.gross_amount_edit = QDoubleSpinBox()
        self.gross_amount_edit.setRange(
            0,
            999999999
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

        self.table = QTableWidget()

        self.table.setColumnCount(7)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Számla",
            "Vállalkozó",
            "Partner",
            "Dátum",
            "Összeg",
            "Státusz"
        ])

        form = QFormLayout()

        form.addRow(
            "Vállalkozó",
            self.taxpayer_combo
        )

        form.addRow(
            "Számlaszám",
            self.invoice_number_edit
        )

        form.addRow(
            "Partner",
            self.partner_edit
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

        self.table.cellClicked.connect(
            self.load_selected_invoice
        )

        self.load_taxpayers()
        self.load_invoices()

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

    def new_invoice(self):

        self.current_invoice_id = None

        self.invoice_number_edit.clear()
        self.partner_edit.clear()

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

        if self.taxpayer_combo.count() == 0:

            QMessageBox.warning(
                self,
                "Hiba",
                "Nincs vállalkozó."
            )

            return

        if not self.invoice_number_edit.text().strip():

            QMessageBox.warning(
                self,
                "Hiba",
                "A számlaszám kötelező."
            )

            return

        taxpayer_id = self.taxpayer_combo.currentData()

        conn = get_connection()

        if self.current_invoice_id is None:

            conn.execute(
                """
                INSERT INTO invoices
                (
                    taxpayer_id,
                    invoice_number,
                    invoice_date,
                    due_date,
                    partner_name,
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
                    self.invoice_number_edit.text().strip(),
                    self.invoice_date_edit.date().toString(
        
