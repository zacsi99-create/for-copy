from datetime import datetime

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
    QLabel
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
            "Kapcsolat teszt"
        )

        self.import_button = QPushButton(
            "Számlák importálása"
        )

        self.import_button.setEnabled(False)

        self.status_label = QLabel(
            "NAV import: hitelesítési javítás szükséges."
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

        form.addRow(
            "Import kezdete",
            self.date_from_edit
        )

        form.addRow(
            "Import vége",
            self.date_to_edit
        )

        layout = QVBoxLayout(self)

        layout.addLayout(form)
        layout.addWidget(self.save_button)
        layout.addWidget(self.test_button)
        layout.addWidget(self.import_button)
        layout.addWidget(self.status_label)
        layout.addWidget(self.log_table)

        for field in self.fields.values():
            field.textChanged.connect(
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

        self.load_connection()
        self.load_logs()

    def mark_dirty(self):
        self.dirty = True

    def get_taxpayer_id(self):
        return get_current_taxpayer_id()

    def load_connection(self):

        taxpayer_id = self.get_taxpayer_id()

        if (
            self.dirty
            and self.loaded_taxpayer_id is not None
            and taxpayer_id != self.loaded_taxpayer_id
        ):
            QMessageBox.warning(
                self,
                "Nem mentett adatok",
                "A NAV kapcsolati adatok módosultak. "
                "Mentsd el őket, mielőtt másik "
                "vállalkozóra váltasz."
            )
            return

        if (
            taxpayer_id == self.loaded_taxpayer_id
            and self.dirty
        ):
            return

        if taxpayer_id is None:
            return

        conn = get_connection()

        try:
            row = conn.execute(
                """
                SELECT *
                FROM nav_connections
                WHERE taxpayer_id = ?
                """,
                (taxpayer_id,)
            ).fetchone()
        finally:
            conn.close()

        for field in self.fields.values():
            field.blockSignals(True)
            field.clear()

        if row is not None:
            for name, field in self.fields.items():
                field.setText(row[name] or "")

        for field in self.fields.values():
            field.blockSignals(False)

        self.loaded_taxpayer_id = taxpayer_id
        self.dirty = False

    def save_connection(self):

        taxpayer_id = self.get_taxpayer_id()

        if taxpayer_id is None:
            QMessageBox.warning(
                self,
                "Hiba",
                "Nincs aktív vállalkozó."
            )
            return

        if (
            self.loaded_taxpayer_id is not None
            and taxpayer_id != self.loaded_taxpayer_id
        ):
            QMessageBox.warning(
                self,
                "Hiba",
                "A megjelenített adatok másik "
                "vállalkozóhoz tartoznak."
            )
            return

        values = {
            name: field.text().strip()
            for name, field in self.fields.items()
        }

        conn = get_connection()

        try:
            conn.execute(
                """
                INSERT INTO nav_connections (
                    taxpayer_id,
                    technical_user,
                    login_name,
                    password,
                    tax_number,
                    signature_key,
                    exchange_key,
                    software_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(taxpayer_id)
                DO UPDATE SET
                    technical_user=excluded.technical_user,
                    login_name=excluded.login_name,
                    password=excluded.password,
                    tax_number=excluded.tax_number,
                    signature_key=excluded.signature_key,
                    exchange_key=excluded.exchange_key,
                    software_id=excluded.software_id
                """,
                (
                    taxpayer_id,
                    values["technical_user"],
                    values["login_name"],
                    values["password"],
                    values["tax_number"],
                    values["signature_key"],
                    values["exchange_key"],
                    values["software_id"]
                )
            )

            conn.commit()

        except Exception as ex:
            conn.rollback()
            QMessageBox.critical(
                self,
                "Mentési hiba",
                str(ex)
            )
            return

        finally:
            conn.close()

        self.loaded_taxpayer_id = taxpayer_id
        self.dirty = False

        QMessageBox.information(
            self,
            "Mentés",
            "NAV kapcsolati adatok mentve."
        )

    def test_connection(self):

        try:
            client = NAVApiClient(
                self.technical_user_edit.text().strip(),
                self.login_name_edit.text().strip(),
                self.password_edit.text().strip(),
                self.signature_key_edit.text().strip(),
                self.exchange_key_edit.text().strip(),
                self.tax_number_edit.text().strip(),
                self.software_id_edit.text().strip()
            )

            client.test_connection()

        except NotImplementedError as ex:
            QMessageBox.warning(
                self,
                "NAV kapcsolatteszt",
                str(ex)
            )

        except Exception:
            QMessageBox.critical(
                self,
                "NAV kapcsolatteszt",
                "A kapcsolatteszt hibával leállt. "
                "A hitelesítést ellenőrizni kell."
            )

    def import_invoices(self):

        QMessageBox.warning(
            self,
            "NAV import",
            "Az import a NAV API hitelesítési "
            "javításáig le van tiltva."
        )

    def load_logs(self):

        taxpayer_id = self.get_taxpayer_id()

        self.log_table.setRowCount(0)

        if taxpayer_id is None:
            return

        conn = get_connection()

        try:
            rows = conn.execute(
                """
                SELECT
                    id,
                    import_type,
                    import_started,
                    import_finished,
                    imported_count,
                    status,
                    error_message
                FROM import_logs
                WHERE taxpayer_id = ?
                ORDER BY id DESC
                LIMIT 100
                """,
                (taxpayer_id,)
            ).fetchall()
        finally:
            conn.close()

        self.log_table.setRowCount(len(rows))

        for row_index, row in enumerate(rows):

            values = [
                str(row["id"]),
                row["import_type"] or "",
                row["import_started"] or "",
                row["import_finished"] or "",
                str(row["imported_count"] or 0),
                row["status"] or "",
                row["error_message"] or ""
            ]

            for column, value in enumerate(values):
                self.log_table.setItem(
                    row_index,
                    column,
                    QTableWidgetItem(value)
                )

        self.log_table.resizeColumnsToContents()
