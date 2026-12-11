from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QFormLayout,
    QLineEdit,
    QPushButton,
    QMessageBox,
    QDateEdit,
    QTableWidget,
    QTableWidgetItem,
    QLabel,
    QCheckBox,
    QHBoxLayout
)

from database import get_connection
from nav_api_client import NAVApiClient
from app_context import get_current_taxpayer_id


class ImportWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.loaded_taxpayer_id = None
        self.dirty = False

        self.technical_user_edit = QLineEdit()
        self.login_name_edit = QLineEdit()

        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.tax_number_edit = QLineEdit()

        self.signature_key_edit = QLineEdit()
        self.signature_key_edit.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.exchange_key_edit = QLineEdit()
        self.exchange_key_edit.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.software_id_edit = QLineEdit()

        self.test_mode_check = QCheckBox(
            "NAV tesztrendszer használata"
        )

        self.fields = {
            "technical_user": self.technical_user_edit,
            "login_name": self.login_name_edit,
            "password": self.password_edit,
            "tax_number": self.tax_number_edit,
            "signature_key": self.signature_key_edit,
            "exchange_key": self.exchange_key_edit,
            "software_id": self.software_id_edit
        }

        self.date_from_edit = QDateEdit()
        self.date_from_edit.setCalendarPopup(True)
        self.date_from_edit.setDate(
            QDate.currentDate().addMonths(-1)
        )

        self.date_to_edit = QDateEdit()
        self.date_to_edit.setCalendarPopup(True)
        self.date_to_edit.setDate(
            QDate.currentDate()
        )

        self.save_button = QPushButton(
            "NAV kapcsolat mentése"
        )

        self.test_button = QPushButton(
            "Kapcsolat tesztelése"
        )

        self.import_button = QPushButton(
            "Számlák importálása"
        )

        self.import_button.setEnabled(False)

        self.refresh_button = QPushButton(
            "Adatok frissítése"
        )

        self.status_label = QLabel(
            "NAV import: előkészítés alatt."
        )

        self.log_table = QTableWidget()
        self.log_table.setColumnCount(7)

        self.log_table.setHorizontalHeaderLabels([
            "ID",
            "Típus",
            "Indult",
            "Befejezve",
            "Importált",
            "Státusz",
            "Hibaüzenet"
        ])

        form = QFormLayout()

        form.addRow(
            "Technikai felhasználó",
            self.technical_user_edit
        )

        form.addRow(
            "Bejelentkezési név",
            self.login_name_edit
        )

        form.addRow(
            "Jelszó",
            self.password_edit
        )

        form.addRow(
            "Adószám",
            self.tax_number_edit
        )

        form.addRow(
            "Aláírókulcs",
            self.signature_key_edit
        )

        form.addRow(
            "Cserekulcs",
            self.exchange_key_edit
        )

        form.addRow(
            "Software ID",
            self.software_id_edit
        )

        form.addRow(self.test_mode_check)

        form.addRow(
            "Import kezdete",
            self.date_from_edit
        )

        form.addRow(
            "Import vége",
            self.date_to_edit
        )

        buttons = QHBoxLayout()

        buttons.addWidget(self.save_button)
        buttons.addWidget(self.test_button)
        buttons.addWidget(self.refresh_button)

        layout = QVBoxLayout(self)

        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(self.import_button)
        layout.addWidget(self.status_label)
        layout.addWidget(self.log_table)

        for field in self.fields.values():
            field.textChanged.connect(
                self.mark_dirty
            )

        self.test_mode_check.toggled.connect(
            self.mark_dirty
        )

        self.save_button.clicked.connect(
            self.save_connection
        )

        self.test_button.clicked.connect(
            self.test_connection
        )

        self.import_button.clicked.connect(
            self.import_invoices
        )

        self.refresh_button.clicked.connect(
            self.refresh_data
        )

        self.load_connection()
        self.load_logs()

    def mark_dirty(self, *args):
        self.dirty = True

    def get_taxpayer_id(self):
        return get_current_taxpayer_id()

    def get_connection_values(self):

        return {
            name: field.text().strip()
            for name, field in self.fields.items()
        }

    def validate_credentials(self):

        values = self.get_connection_values()

        required = [
            "login_name",
            "password",
            "tax_number",
            "signature_key",
            "software_id"
        ]

        missing = [
            name
            for name in required
            if not values[name]
        ]

        if missing:
            raise ValueError(
                "Hiányzó NAV-adatok: "
                + ", ".join(missing)
            )

        if not (
            values["tax_number"][:8].isdigit()
            and len(values["tax_number"]) >= 8
        ):
            raise ValueError(
                "Érvé
