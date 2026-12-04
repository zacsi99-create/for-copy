from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QFormLayout,
    QComboBox,
    QLineEdit,
    QPushButton,
    QMessageBox
)

from database import get_connection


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

        self.signature_key_edit = QLineEdit()

        self.exchange_key_edit = QLineEdit()

        self.save_button = QPushButton(
            "NAV kapcsolat mentése"
        )

        self.test_button = QPushButton(
            "Kapcsolat teszt"
        )

        self.import_button = QPushButton(
            "Számlák importálása"
        )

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
            "Signature Key",
            self.signature_key_edit
        )

        form.addRow(
            "Exchange Key",
            self.exchange_key_edit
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
            self.load_connection
        )

        self.load_taxpayers()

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

    def load_connection(self):

        if self.taxpayer_combo.count() == 0:
            return

        taxpayer_id = (
            self.taxpayer_combo.currentData()
        )

        conn = get_connection()

        row = conn.execute(
            """
     
