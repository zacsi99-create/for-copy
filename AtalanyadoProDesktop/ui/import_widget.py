from datetime import datetime

from PySide6.QtCore import QDate, QThread, Signal
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLineEdit,
    QPushButton,
    QMessageBox,
    QDateEdit,
    QTableWidget,
    QTableWidgetItem,
    QLabel,
    QCheckBox,
    QGroupBox
)

from database import get_connection
from app_context import get_current_taxpayer_id
from nav_api_client import NAVApiClient
from nav_import_service import InvoiceImportService


class NAVImportWorker(QThread):

    finished_result = Signal(object)
    failed = Signal(str)

    def __init__(
        self,
        credentials,
        taxpayer_id,
        date_from,
        date_to
    ):
        super().__init__()

        self.credentials = credentials.copy()
        self.taxpayer_id = taxpayer_id
        self.date_from = date_from
        self.date_to = date_to

    def run(self):

        try:
            client = NAVApiClient(
                technical_user=self.credentials[
                    "technical_user"
                ],
                login_name=self.credentials[
                    "login_name"
                ],
                password=self.credentials[
                    "password"
                ],
                signature_key=self.credentials[
                    "signature_key"
                ],
                exchange_key=self.credentials[
                    "exchange_key"
                ],
                tax_number=self.credentials[
                    "tax_number"
                ],
                software_id=self.credentials[
                    "software_id"
                ],
                test_mode=self.credentials[
                    "test_mode"
                ]
            )

            invoices = client.query_invoices(
                self.date_from,
                self.date_to
            )

            if not isinstance(invoices, list):
                raise RuntimeError(
                    "A NAV nem adott vissza "
                    "feldolgozható számlalistát."
                )

            # Az éles adatbázis-importot csak
            # külön engedélyezett, ellenőrzött
            # NAV-klienssel lehet aktiválni.
            self.finished_result.emit({
                "fetched_count": len(invoices),
                "invoices": invoices
            })

        except Exception as ex:
            self.failed.emit(str(ex))


class ImportWidget(QWidget):

    # A NAV-kliens XML-megfelelősége és a
    # módosító számlák kezelése még nem
    # hitelesített. Éles mentés letiltva.
    ENABLE_DATABASE_IMPORT = False

    def __init__(self):
        super().__init__()

        self.loaded_taxpayer_id = None
        self.dirty = False
        self.worker = None
        self.current_log_id = None

        self.create_fields()
        self.create_layout()
        self.connect_signals()

        self.load_connection()
        self.load_logs()

    def create_fields(self):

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
            "NAV tesztrendszer"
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
            "NAV számlák lekérdezése"
        )

        self.refresh_button = QPushButton(
            "Frissítés"
        )

        self.status_label = QLabel(
            "NAV kapcsolat ellenőrzésre vár."
        )

        self.result_label = QLabel(
            "Lekérdezett számlák: 0"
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

        self.log_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

    def create_layout(self):

        layout = QVBoxLayout(self)

        connection_group = QGroupBox(
            "NAV kapcsolati adatok"
        )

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

        connection_group.setLayout(form)

        layout.addWidget(connection_group)

        date_group = QGroupBox(
            "Lekérdezési időszak"
        )

        date_form = QFormLayout()

        date_form.addRow(
            "Kezdődátum",
            self.date_from_edit
        )

        date_form.addRow(
            "Záródátum",
            self.date_to_edit
        )

        date_group.setLayout(date_form)

        layout.addWidget(date_group)

        buttons = QHBoxLayout()

        buttons.addWidget(self.save_button)
        buttons.addWidget(self.test_button)
        buttons.addWidget(self.refresh_button)

        layout.addLayout(buttons)

        layout.addWidget(self.import_button)
        layout.addWidget(self.status_label)
        layout.addWidget(self.result_label)

        layout.addWidget(
            QLabel("NAV műveleti napló")
        )

        layout.addWidget(self.log_table)

    def connect_signals(self):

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

    def mark_dirty(self, *args):
        self.dirty = True

    def get_taxpayer_id(self):
        return get_current_taxpayer_id()

    def get_credentials(self):

        result = {
            name: field.text().strip()
            for name, field in self.fields.items()
        }

        result["test_mode"] = (
            self.test_mode_check.isChecked()
        )

        return result

    def validate_credentials(self):

        values = self.get_credentials()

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

        tax_number = "".join(
            c for c in values["tax_number"]
            if c.isdigit()
        )

        if len(tax_number) < 8:
            raise ValueError(
                "Érvénytelen adószám."
            )

        values["tax_number"] = tax_number[:8]

        return values

    def load_connection(self):

        taxpayer_id = self.get_taxpayer_id()

        if taxpayer_id is None:
            return

        if self.dirty:
            if taxpayer_id != self.loaded_taxpayer_id:
                self.status_label.setText(
                    "FIGYELEM: mentetlen NAV-adatok. "
                    "Vállalkozóváltás előtt mentés szükséges."
                )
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

        self.test_mode_check.blockSignals(True)
        self.test_mode_check.setChecked(False)

        if row is not None:

            for name, field in self.fields.items():
                field.setText(row[name] or "")

            self.test_mode_check.setChecked(
                bool(row["test_mode"])
            )

        for field in self.fields.values():
            field.blockSignals(False)

        self.test_mode_check.blockSignals(False)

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
            and self.loaded_taxpayer_id != taxpayer_id
        ):
            QMessageBox.warning(
                self,
                "Hiba",
                "A megjelenített NAV-adatok "
                "másik vállalkozóhoz tartoznak."
            )
            return

        values = self.get_credentials()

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
                    software_id,
                    test_mode
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(taxpayer_id)
                DO UPDATE SET
                    technical_user=excluded.technical_user,
                    login_name=excluded.login_name,
                    password=excluded.password,
                    tax_number=excluded.tax_number,
                    signature_key=excluded.signature_key,
                    exchange_key=excluded.exchange_key,
                    software_id=excluded.software_id,
                    test_mode=excluded.test_mode
                """,
                (
                    taxpayer_id,
                    values["technical_user"],
                    values["login_name"],
                    values["password"],
                    values["tax_number"],
                    values["signature_key"],
                    values["exchange_key"],
                    values["software_id"],
                    int(values["test_mode"])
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

        self.status_label.setText(
            "NAV kapcsolati adatok mentve."
        )

    def test_connection(self):

        if self.dirty:
            QMessageBox.warning(
                self,
                "Mentés szükséges",
                "Előbb mentsd el a NAV-adatokat."
            )
            return

        try:
            credentials = self.validate_credentials()

            client = NAVApiClient(
                technical_user=credentials[
                    "technical_user"
                ],
                login_name=credentials[
                    "login_name"
                ],
                password=credentials[
                    "password"
                ],
                signature_key=credentials[
                    "signature_key"
                ],
                exchange_key=credentials[
                    "exchange_key"
                ],
                tax_number=credentials[
                    "tax_number"
                ],
                software_id=credentials[
                    "software_id"
                ],
                test_mode=credentials[
                    "test_mode"
                ]
            )

            if client.test_connection() is not True:
                raise RuntimeError(
                    "A NAV nem igazolta a kapcsolatot."
                )

            self.status_label.setText(
                "NAV API-válasz: OK"
            )

            QMessageBox.information(
                self,
                "NAV",
                "A NAV API-kérés sikeres."
            )

        except Exception as ex:

            self.status_label.setText(
                "NAV kapcsolati hiba."
            )

            QMessageBox.critical(
                self,
                "NAV hiba",
                str(ex)
            )

    def create_log(self, taxpayer_id):

        conn = get_connection()

        try:
            cursor = conn.execute(
                """
                INSERT INTO import_logs (
                    taxpayer_id,
                    import_type,
                    import_started,
                    imported_count,
                    status
                )
                VALUES (?, ?, ?, 0, 'RUNNING')
                """,
                (
                    taxpayer_id,
                    "NAV_INVOICES",
                    datetime.now().isoformat()
                )
            )

            conn.commit()

            return cursor.lastrowid

        finally:
            conn.close()

    def update_log(
        self,
        log_id,
        status,
        imported_count=0,
        error_message=None
    ):

        conn = get_connection()

        try:
            conn.execute(
                """
                UPDATE import_logs
                SET
                    import_finished=?,
                    imported_count=?,
                    status=?,
                    error_message=?
                WHERE id=?
                """,
                (
                    datetime.now().isoformat(),
                    imported_count,
                    status,
                    error_message,
                    log_id
                )
            )

            conn.commit()

        finally:
            conn.close()

    def import_invoices(self):

        if self.worker is not None:
            QMessageBox.warning(
                self,
                "NAV",
                "Már folyamatban van egy lekérdezés."
            )
            return

        taxpayer_id = self.get_taxpayer_id()

        if taxpayer_id is None:
            QMessageBox.warning(
                self,
                "Hiba",
                "Nincs aktív vállalkozó."
            )
            return

        if self.dirty:
            QMessageBox.warning(
                self,
                "Mentés szükséges",
                "Előbb mentsd el a NAV-adatokat."
            )
            return

        date_from = self.date_from_edit.date()
        date_to = self.date_to_edit.date()

        if date_from > date_to:
            QMessageBox.warning(
                self,
                "Hibás időszak",
                "A kezdődátum későbbi "
                "a záródátumnál."
            )
            return

        try:
            credentials = self.validate_credentials()

        except Exception as ex:
            QMessageBox.warning(
                self,
                "Hibás NAV-adatok",
                str(ex)
            )
            return

        self.current_log_id = self.create_log(
            taxpayer_id
        )

        self.import_button.setEnabled(False)
        self.test_button.setEnabled(False)
        self.save_button.setEnabled(False)
        self.refresh_button.setEnabled(False)

        self.status_label.setText(
            "NAV számlák lekérdezése folyamatban..."
        )

        self.worker = NAVImportWorker(
            credentials,
            taxpayer_id,
            date_from.toString("yyyy-MM-dd"),
            date_to.toString("yyyy-MM-dd")
        )

        self.worker.finished_result.connect(
            self.import_finished
        )

        self.worker.failed.connect(
            self.import_failed
        )

        self.worker.finished.connect(
            self.worker_finished
        )

        self.worker.start()

    def import_finished(self, result):

        invoices = result["invoices"]

        self.result_label.setText(
            f"Lekérdezett számlák: {len(invoices)}"
        )

        if not self.ENABLE_DATABASE_IMPORT:

            self.update_log(
                self.current_log_id,
                "VALIDATION_ONLY",
                0,
                "A NAV lekérdezés lefutott, "
                "de az adatbázis-import még "
                "nincs engedélyezve."
            )

            self.status_label.setText(
                "NAV lekérdezés befejezve. "
                "Adatbázis-mentés nem történt."
            )

            self.load_logs()
            return

        try:
            importer = InvoiceImportService()

            result = importer.import_invoices(
                self.worker.taxpayer_id,
                invoices
            )

            imported = result["imported_count"]
            skipped = result["skipped_count"]
            errors = result["errors"]

            if errors:
                status = "PARTIAL_ERROR"
                error_message = "\n".join(
                    f"{item['invoice_number']}: "
                    f"{item['error']}"
                    for item in errors
                )

            else:
                status = "SUCCESS"
                error_message = None

            self.update_log(
                self.current_log_id,
                status,
                imported,
                error_message
            )

            self.result_label.setText(
                f"Importált: {imported} | "
                f"Kihagyott: {skipped} | "
                f"Hibás: {len(errors)}"
            )

            self.status_label.setText(
                "NAV import feldolgozva."
            )

        except Exception as ex:

            self.update_log(
                self.current_log_id,
                "ERROR",
                0,
                str(ex)
            )

            self.status_label.setText(
                "NAV importhiba."
            )

        self.load_logs()

    def import_failed(self, error_message):

        self.update_log(
            self.current_log_id,
            "ERROR",
            0,
            error_message
        )

        self.status_label.setText(
            "NAV lekérdezési hiba."
        )

        self.load_logs()

        QMessageBox.critical(
            self,
            "NAV hiba",
            error_message
        )

    def worker_finished(self):

        self.import_button.setEnabled(True)
        self.test_button.setEnabled(True)
        self.save_button.setEnabled(True)
        self.refresh_button.setEnabled(True)

        if self.worker is not None:
            self.worker.deleteLater()
            self.worker = None

        self.current_log_id = None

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

    def refresh_data(self):

        if self.worker is not None:
            return

        if self.dirty:
            self.status_label.setText(
                "Mentetlen NAV kapcsolati adatok."
            )
            return

        self.load_connection()
        self.load_logs()
