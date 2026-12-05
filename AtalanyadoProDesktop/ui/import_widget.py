from datetime import datetime

from PySide6.QtCore import QDate

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QFormLayout,
    QComboBox,
    QLineEdit,
    QPushButton,
    QMessageBox,
    QDateEdit,
    QTableWidget,
    QTableWidgetItem
)

from database import get_connection
from nav_api_client import NAVApiClient
from nav_import_service import InvoiceImportService


class ImportWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.taxpayer_combo = QComboBox()

        self.technical_user_edit = QLineEdit()

        self.login_name_edit = QLineEdit()

        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(
            QLineEdit.Password
        )

        self.tax_number_edit = QLineEdit()

        self.signature_key_edit = QLineEdit()

        self.exchange_key_edit = QLineEdit()

        self.software_id_edit = QLineEdit()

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

        self.log_table = QTableWidget()

        self.log_table.setColumnCount(6)

        self.log_table.setHorizontalHeaderLabels([
            "ID",
            "Típus",
            "Indult",
            "Befejezve",
            "Importált",
            "Státusz"
        ])

        form = QFormLayout()

        form.addRow(
            "Vállalkozó",
            self.taxpayer_combo
        )

        form.addRow(
            "Technical User",
            self.technical_user_edit
        )

        form.addRow(
            "Login Name",
            self.login_name_edit
        )

        form.addRow(
            "Password",
            self.password_edit
        )

        form.addRow(
            "Adószám",
            self.tax_number_edit
        )

        form.addRow(
            "Signature Key",
            self.signature_key_edit
        )

        form.addRow(
            "Exchange Key",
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

        layout = QVBoxLayout()

        layout.addLayout(form)

        layout.addWidget(
            self.save_button
        )

        layout.addWidget(
            self.test_button
        )

        layout.addWidget(
            self.import_button
        )

        layout.addWidget(
            self.log_table
        )

        self.setLayout(layout)

        self.save_button.clicked.connect(
            self.save_connection
        )

        self.test_button.clicked.connect(
            self.test_connection
        )

        self.import_button.clicked.connect(
            self.import_invoices
        )

        self.taxpayer_combo.currentIndexChanged.connect(
            self.on_taxpayer_changed
        )

        self.load_taxpayers()

    def on_taxpayer_changed(self):

        self.load_connection()
        self.load_logs()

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

        if rows:

            self.load_connection()
            self.load_logs()

    def load_connection(self):

        self.technical_user_edit.clear()
        self.login_name_edit.clear()
        self.password_edit.clear()
        self.tax_number_edit.clear()
        self.signature_key_edit.clear()
        self.exchange_key_edit.clear()
        self.software_id_edit.clear()

        if self.taxpayer_combo.count() == 0:
            return

        taxpayer_id = (
            self.taxpayer_combo.currentData()
        )

        conn = get_connection()

        row = conn.execute(
            """
            SELECT *
            FROM nav_connections
            WHERE taxpayer_id = ?
            """,
            (
                taxpayer_id,
            )
        ).fetchone()

        conn.close()

        if row is None:
            return

        self.technical_user_edit.setText(
            row["technical_user"] or ""
        )

        self.login_name_edit.setText(
            row["login_name"] or ""
        )

        self.password_edit.setText(
            row["password"] or ""
        )

        self.tax_number_edit.setText(
            row["tax_number"] or ""
        )

        self.signature_key_edit.setText(
            row["signature_key"] or ""
        )

        self.exchange_key_edit.setText(
            row["exchange_key"] or ""
        )

        self.software_id_edit.setText(
            row["software_id"] or ""
        )

    def save_connection(self):

        if self.taxpayer_combo.count() == 0:

            QMessageBox.warning(
                self,
                "Hiba",
                "Nincs vállalkozó."
            )

            return

        taxpayer_id = (
            self.taxpayer_combo.currentData()
        )

        conn = get_connection()

        existing = conn.execute(
            """
            SELECT id
            FROM nav_connections
            WHERE taxpayer_id = ?
            """,
            (
                taxpayer_id,
            )
        ).fetchone()

        if existing:

            conn.execute(
                """
                UPDATE nav_connections
                SET
                    technical_user=?,
                    login_name=?,
                    password=?,
                    tax_number=?,
                    signature_key=?,
                    exchange_key=?,
                    software_id=?
                WHERE taxpayer_id=?
                """,
                (
                    self.technical_user_edit.text().strip(),
                    self.login_name_edit.text().strip(),
                    self.password_edit.text().strip(),
                    self.tax_number_edit.text().strip(),
                    self.signature_key_edit.text().strip(),
                    self.exchange_key_edit.text().strip(),
                    self.software_id_edit.text().strip(),
                    taxpayer_id
                )
            )

        else:

            conn.execute(
                """
                INSERT INTO nav_connections
                (
                    taxpayer_id,
                    technical_user,
                    login_name,
                    password,
                    tax_number,
                    signature_key,
                    exchange_key,
                    software_id
                )
                VALUES
                (
                    ?,?,?,?,?,?,?,?
                )
                """,
                (
                    taxpayer_id,
                    self.technical_user_edit.text().strip(),
                    self.login_name_edit.text().strip(),
                    self.password_edit.text().strip(),
                    self.tax_number_edit.text().strip(),
                    self.signature_key_edit.text().strip(),
                    self.exchange_key_edit.text().strip(),
                    self.software_id_edit.text().strip()
                )
            )

        conn.commit()
        conn.close()

        QMessageBox.information(
            self,
            "Mentés",
            "NAV kapcsolat mentve."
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

            if client.test_connection():

                QMessageBox.information(
                    self,
                    "NAV",
                    "Kapcsolat rendben."
                )

            else:

                QMessageBox.warning(
                    self,
                    "NAV",
                    "Kapcsolati hiba."
                )

        except Exception as ex:

            QMessageBox.critical(
                self,
                "Hiba",
                str(ex)
            )

    def import_invoices(self):

        if self.taxpayer_combo.count() == 0:
            return

        taxpayer_id = (
            self.taxpayer_combo.currentData()
        )

        started = datetime.now()

        conn = get_connection()

        cur = conn.execute(
            """
            INSERT INTO import_logs
            (
                taxpayer_id,
                import_type,
                import_started,
                status
            )
            VALUES
            (
                ?,?,?,?
            )
            """,
            (
                taxpayer_id,
                "NAV_INVOICES",
                started.isoformat(),
                "RUNNING"
            )
        )

        log_id = cur.lastrowid

        conn.commit()
        conn.close()

        imported_count = 0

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

            invoices = client.query_invoices(
                self.date_from_edit.date().toString(
                    "yyyy-MM-dd"
                ),
                self.date_to_edit.date().toString(
                    "yyyy-MM-dd"
                )
            )

            importer = (
                InvoiceImportService()
            )

            for invoice in invoices:

                if importer.import_invoice(
                    taxpayer_id=taxpayer_id,
                    invoice_number=invoice.get(
                        "invoice_number",
                        ""
                    ),
                    invoice_date=invoice.get(
                        "invoice_date",
                        ""
                    ),
                    completion_date=invoice.get(
                        "completion_date",
                        ""
                    ),
                    gross_amount=invoice.get(
                        "gross_amount",
                        0
                    ),
                    partner_name=invoice.get(
                        "customer_name",
                        ""
                    ),
                    partner_tax_number=invoice.get(
                        "customer_tax_number",
                        ""
                    ),
                    nav_transaction_id=invoice.get(
                        "transaction_id",
                        ""
                    )
                ):
                    imported_count += 1

            conn = get_connection()

            conn.execute(
                """
                UPDATE import_logs
                SET
                    import_finished=?,
                    imported_count=?,
                    status='SUCCESS'
                WHERE id=?
                """,
                (
                    datetime.now().isoformat(),
                    imported_count,
                    log_id
                )
            )

            conn.commit()
            conn.close()

            self.load_logs()

            QMessageBox.information(
                self,
                "Import",
                f"{imported_count} számla importálva."
            )

        except Exception as ex:

            conn = get_connection()

            conn.execute(
                """
                UPDATE import_logs
                SET
                    import_finished=?,
                    imported_count=?,
                    status='ERROR',
                    error_message=?
                WHERE id=?
                """,
                (
                    datetime.now().isoformat(),
                    imported_count,
                    str(ex),
                    log_id
                )
            )

            conn.commit()
            conn.close()

            self.load_logs()

            QMessageBox.critical(
                self,
                "Hiba",
                str(ex)
            )

    def load_logs(self):

        self.log_table.setRowCount(0)

        if self.taxpayer_combo.count() == 0:
            return

        taxpayer_id = (
            self.taxpayer_combo.currentData()
        )

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                id,
                import_type,
                import_started,
                import_finished,
                imported_count,
                status
            FROM import_logs
            WHERE taxpayer_id = ?
            ORDER BY id DESC
            """
            ,
            (
                taxpayer_id,
            )
        ).fetchall()

        conn.close()

        self.log_table.setRowCount(
            len(rows)
        )

        for row_idx, row in enumerate(rows):

            values = [
                str(row["id"]),
                row["import_type"] or "",
                row["import_started"] or "",
                row["import_finished"] or "",
                str(row["imported_count"] or 0),
                row["status"] or ""
            ]

            for col_idx, value in enumerate(values):

                self.log_table.setItem(
                    row_idx,
                    col_idx,
                    QTableWidgetItem(value)
                )

        self.log_table.resizeColumnsToContents()
