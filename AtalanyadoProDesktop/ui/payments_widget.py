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

        self.table = QTableWidget()

        self.table.setColumnCount(8)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Számla",
            "Beérkezés",
            "Összeg",
            "Kivonat",
            "Kivonat dátum",
            "Vállalkozó",
            "Partner"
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

        self.delete_button.
