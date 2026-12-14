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
    QGroupBox,
    QTabWidget,
    QFileDialog
)

from database import get_connection
from app_context import get_current_taxpayer_id
from nav_api_client import NAVApiClient
from nav_invoice_review import NAVInvoiceReview
from nav_review_excel import NAVReviewExcel


class NAVImportWorker(QThread):

    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, credentials, date_from, date_to):
        super().__init__()

        self.credentials = credentials.copy()
        self.date_from = date_from
        self.date_to = date_to

    def run(self):

        try:
            client = NAVApiClient(**self.credentials)

            invoices = client.query_invoices(
                self.date_from,
                self.date_to
            )

            if not isinstance(invoices, list):
                raise RuntimeError(
                    "A NAV nem adott vissza számlalistát."
                )

            review = NAVInvoiceReview()

            summary = review.process_invoices(invoices)

            self.completed.emit(summary)

        except Exception as ex:
            self.failed.emit(str(ex))


class ImportWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.loaded_taxpayer_id = None
        self.dirty = False
        self.worker = None
        self.current_log_id = None

        self.last_review = None
        self.review_taxpayer_id = None
        self.review_taxpayer_name = None
        self.review_tax_year = None

        self.create_fields()
        self.create_layout()
        self.connect_signals()

        self.load_connection()
        self.load_logs()

    def create_fields(self):

        self.fields = {}

        self.labels = {
            "technical_user": "Technikai felhasználó",
            "login_name": "Bejelentkezési név",
            "password": "Jelszó",
            "tax_number": "Adószám",
            "signature_key": "Aláírókulcs",
            "exchange_key": "Cserekulcs",
            "software_id": "Software ID"
        }

        for name in self.labels:

            edit = QLineEdit()

            if name in (
                "password",
                "signature_key",
                "exchange_key"
            ):
                edit.setEchoMode(
                    QLineEdit.EchoMode.Password
                )

            self.fields[name] = edit

        self.test_mode_check = QCheckBox(
            "NAV tesztrendszer"
        )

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

        self.export_button = QPushButton(
            "Ellenőrzési lista exportálása Excelbe"
        )

        self.export_button.setEnabled(False)

        self.refresh_button = QPushButton(
            "Frissítés"
        )

        self.status_label = QLabel(
            "NAV kapcsolat ellenőrzésre vár."
        )

        self.summary_label = QLabel(
            "Nincs feldolgozott számlalista."
        )

        self.review_table = QTableWidget()
        self.review_table.setColumnCount(4)

        self.review_table.setHorizontalHeaderLabels([
            "Számlaszám",
            "Státusz",
            "Művelet",
            "Megjegyzés"
        ])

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

        for table in (
            self.review_table,
            self.log_table
        ):
            table.setEditTriggers(
                QTableWidget.EditTrigger.NoEditTriggers
            )

    def create_layout(self):

        layout = QVBoxLayout(self)

        connection_group = QGroupBox(
            "NAV kapcsolati adatok"
        )

        form = QFormLayout()

        for name, label in self.labels.items():
            form.addRow(label, self.fields[name])

        form.addRow(self.test_mode_check)

        connection_group.setLayout(form)
        layout.addWidget(connection_group)

        dates = QFormLayout()

        dates.addRow(
            "Kezdődátum",
            self.date_from_edit
        )

        dates.addRow(
            "Záródátum",
            self.date_to_edit
        )

        layout.addLayout(dates)

        buttons = QHBoxLayout()

        buttons.addWidget(self.save_button)
        buttons.addWidget(self.test_button)
        buttons.addWidget(self.refresh_button)

        layout.addLayout(buttons)

        layout.addWidget(self.import_button)
        layout.addWidget(self.export_button)

        layout.addWidget(self.status_label)
        layout.addWidget(self.summary_label)

        tabs = QTabWidget()

        tabs.addTab(
            self.review_table,
            "Számlaellenőrzés"
        )

        tabs.addTab(
            self.log_table,
            "Importnapló"
        )

        layout.addWidget(tabs)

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

        self.export_button.clicked.connect(
            self.export_review
        )

        self.refresh_button.clicked.connect(
            self.refresh_data
        )

    def mark_dirty(self, *args):
        self.dirty = True

    def get_taxpayer_id(self):
        return get_current_taxpayer_id()

    def clear_review(self):

        self.last_review = None
        self.review_taxpayer_id = None
        self.review_taxpayer_name = None
        self.review_tax_year = None

        self.review_table.setRowCount(0)

        self.summary_label.setText(
            "Nincs feldolgozott számlalista."
        )

        self.export_button.setEnabled(False)

    def credentials(self):

        values = {
            name: field.text().strip()
            for name, field in self.fields.items()
        }

        values["test_mode"] = (
            self.test_mode_check.isChecked()
        )

        required = (
            "login_name",
            "password",
            "tax_number",
            "signature_key",
            "software_id"
        )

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

        return values

    def get_taxpayer_name(self, taxpayer_id):

        conn = get_connection()

        try:
            row = conn.execute(
                """
                SELECT name
                FROM taxpayers
                WHERE id = ?
                """,
                (taxpayer_id,)
            ).fetchone()

        finally:
            conn.close()

        if row is None:
            raise ValueError(
                "A vállalkozó nem található."
            )

        return row["name"]

    def load_connection(self):

        taxpayer_id = self.get_taxpayer_id()

        if taxpayer_id is None:
            return

        if self.worker is not None:
            return

        if self.dirty:
            self.status_label.setText(
                "Mentetlen NAV-adatok. "
                "Előbb mentsd a módosításokat."
            )
            return

        if (
            self.loaded_taxpayer_id is not None
            and taxpayer_id != self.loaded_taxpayer_id
        ):
            self.clear_review()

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

        if row:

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
                    int(self.test_mode_check.isChecked())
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
                "Előbb mentsd a NAV-adatokat."
            )
            return

        if self.get_taxpayer_id() != self.loaded_taxpayer_id:
            QMessageBox.warning(
                self,
                "Hiba",
                "A NAV-adatok nem az aktív "
                "vállalkozóhoz tartoznak."
            )
            return

        try:
            client = NAVApiClient(
                **self.credentials()
            )

            if client.test_connection() is not True:
                raise RuntimeError(
                    "A NAV nem igazolta a kapcsolatot."
                )

            self.status_label.setText(
                "NAV kapcsolat: OK"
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
                    "NAV_REVIEW",
                    datetime.now().isoformat()
                )
            )

            conn.commit()
            return cursor.lastrowid

        finally:
            conn.close()

    def update_log(
        self,
        status,
        imported_count=0,
        error_message=None
    ):

        if self.current_log_id is None:
            return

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
                    self.current_log_id
                )
            )

            conn.commit()

        finally:
            conn.close()

    def import_invoices(self):

        if self.worker is not None:
            return

        taxpayer_id = self.get_taxpayer_id()

        if taxpayer_id is None:
            QMessageBox.warning(
                self,
                "Hiba",
                "Nincs aktív vállalkozó."
            )
            return

        if (
            self.dirty
            or taxpayer_id != self.loaded_taxpayer_id
        ):
            QMessageBox.warning(
                self,
                "Mentés szükséges",
                "Ellenőrizd és mentsd a NAV-adatokat."
            )
            return

        if self.date_from_edit.date() > self.date_to_edit.date():
            QMessageBox.warning(
                self,
                "Hibás időszak",
                "A kezdődátum későbbi a záródátumnál."
            )
            return

        try:
            values = self.credentials()

            taxpayer_name = self.get_taxpayer_name(
                taxpayer_id
            )

            log_id = self.create_log(
                taxpayer_id
            )

        except Exception as ex:
            QMessageBox.critical(
                self,
                "Hiba",
                str(ex)
            )
            return

        self.clear_review()

        self.review_taxpayer_id = taxpayer_id
        self.review_taxpayer_name = taxpayer_name
        self.review_tax_year = (
            self.date_from_edit.date().year()
        )

        self.current_log_id = log_id

        self.summary_label.setText(
            "Lekérdezés folyamatban..."
        )

        for button in (
            self.save_button,
            self.test_button,
            self.import_button,
            self.refresh_button
        ):
            button.setEnabled(False)

        self.worker = NAVImportWorker(
            values,
            self.date_from_edit.date().toString(
                "yyyy-MM-dd"
            ),
            self.date_to_edit.date().toString(
                "yyyy-MM-dd"
            )
        )

        self.worker.completed.connect(
            self.import_completed
        )

        self.worker.failed.connect(
            self.import_failed
        )

        self.worker.finished.connect(
            self.worker_finished
        )

        self.worker.start()

    def import_completed(self, summary):

        self.last_review = summary

        results = summary["results"]

        self.review_table.setRowCount(
            len(results)
        )

        for row_index, item in enumerate(results):

            data = item.get("data") or {}

            values = [
                item.get("invoice_number", ""),
                item.get("status", ""),
                data.get("operation", ""),
                item.get("reason", "")
            ]

            for column, value in enumerate(values):
                self.review_table.setItem(
                    row_index,
                    column,
                    QTableWidgetItem(str(value))
                )

        self.review_table.resizeColumnsToContents()

        self.summary_label.setText(
            f"Összes: {summary['total']} | "
            f"Feldolgozható: {summary['ready']} | "
            f"Ellenőrzendő: {summary['review']} | "
            f"Hibás: {summary['error']} | "
            f"Duplikált: {summary['skipped']}"
        )

        self.update_log(
            "REVIEW_REQUIRED",
            0,
            "Lekérdezés és ellenőrzés megtörtént. "
            "Adatbázis-import nem történt."
        )

        self.status_label.setText(
            "NAV ellenőrzés kész. "
            "Számlák nem kerültek könyvelésre."
        )

        self.export_button.setEnabled(
            bool(results)
        )

        self.load_logs()

    def import_failed(self, message):

        self.update_log(
            "ERROR",
            0,
            message
        )

        self.status_label.setText(
            "NAV lekérdezési hiba."
        )

        self.load_logs()

        QMessageBox.critical(
            self,
            "NAV hiba",
            message
        )

    def worker_finished(self):

        for button in (
            self.save_button,
            self.test_button,
            self.import_button,
            self.refresh_button
        ):
            button.setEnabled(True)

        if self.worker:
            self.worker.deleteLater()
            self.worker = None

        self.current_log_id = None

    def export_review(self):

        if not self.last_review:
            QMessageBox.warning(
                self,
                "Excel-export",
                "Nincs exportálható ellenőrzési lista."
            )
            return

        if (
            self.get_taxpayer_id()
            != self.review_taxpayer_id
        ):
            QMessageBox.warning(
                self,
                "Excel-export",
                "A lista másik vállalkozóhoz tartozik."
            )
            return

        suggested_name = (
            "NAV_ellenorzes_"
            + str(self.review_taxpayer_id)
            + "_"
            + datetime.now().strftime("%Y%m%d_%H%M%S")
            + ".xlsx"
        )

        filename, _ = QFileDialog.getSaveFileName(
            self,
            "NAV ellenőrzési lista mentése",
            suggested_name,
            "Excel fájlok (*.xlsx)"
        )

        if not filename:
            return

        try:
            exporter = NAVReviewExcel(
                taxpayer_name=self.review_taxpayer_name,
                tax_year=self.review_tax_year
            )

            saved_path = exporter.export(
                self.last_review,
                filename
            )

            QMessageBox.information(
                self,
                "Excel-export",
                "Az ellenőrzési lista elmentve:\n"
                + saved_path
            )

        except Exception as ex:
            QMessageBox.critical(
                self,
                "Excel-export hiba",
                str(ex)
            )

    def load_logs(self):

        self.log_table.setRowCount(0)

        taxpayer_id = self.get_taxpayer_id()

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
