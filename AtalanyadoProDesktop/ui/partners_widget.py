from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLineEdit,
    QPushButton,
    QMessageBox,
    QTextEdit,
    QTableWidget,
    QTableWidgetItem
)

from database import get_connection
from ui.main_window import MainWindow


class PartnersWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.current_partner_id = None

        self.name_edit = QLineEdit()

        self.tax_number_edit = QLineEdit()

        self.email_edit = QLineEdit()

        self.phone_edit = QLineEdit()

        self.address_edit = QLineEdit()

        self.notes_edit = QTextEdit()

        self.new_button = QPushButton("Új")

        self.save_button = QPushButton("Mentés")

        self.delete_button = QPushButton("Törlés")

        self.refresh_button = QPushButton(
            "Frissítés"
        )

        self.table = QTableWidget()

        self.table.setColumnCount(5)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Partner",
            "Adószám",
            "Email",
            "Telefon"
        ])

        form = QFormLayout()

        form.addRow(
            "Partner neve",
            self.name_edit
        )

        form.addRow(
            "Adószám",
            self.tax_number_edit
        )

        form.addRow(
            "Email",
            self.email_edit
        )

        form.addRow(
            "Telefon",
            self.phone_edit
        )

        form.addRow(
            "Cím",
            self.address_edit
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

        layout.addWidget(
            self.table
        )

        self.setLayout(layout)

        self.new_button.clicked.connect(
            self.new_partner
        )

        self.save_button.clicked.connect(
            self.save_partner
        )

        self.delete_button.clicked.connect(
            self.delete_partner
        )

        self.refresh_button.clicked.connect(
            self.load_partners
        )

        self.table.cellClicked.connect(
            self.load_selected_partner
        )

        self.load_partners()

    def get_taxpayer_id(self):

        return (
            MainWindow.get_current_taxpayer_id()
        )

    def new_partner(self):

        self.current_partner_id = None

        self.name_edit.clear()

        self.tax_number_edit.clear()

        self.email_edit.clear()

        self.phone_edit.clear()

        self.address_edit.clear()

        self.notes_edit.clear()

    def save_partner(self):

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

        if not self.name_edit.text().strip():

            QMessageBox.warning(
                self,
                "Hiba",
                "A partner neve kötelező."
            )

            return

        conn = get_connection()

        if self.current_partner_id is None:

            conn.execute(
                """
                INSERT INTO partners
                (
                    taxpayer_id,
                    name,
                    tax_number,
                    email,
                    phone,
                    address,
                    notes
                )
                VALUES
                (
                    ?,?,?,?,?,?,?
                )
                """,
                (
                    taxpayer_id,
                    self.name_edit.text().strip(),
                    self.tax_number_edit.text().strip(),
                    self.email_edit.text().strip(),
                    self.phone_edit.text().strip(),
                    self.address_edit.text().strip(),
                    self.notes_edit.toPlainText()
                )
            )

        else:

            conn.execute(
                """
                UPDATE partners
                SET
                    name=?,
                    tax_number=?,
                    email=?,
                    phone=?,
                    address=?,
                    notes=?
                WHERE id=?
                """,
                (
                    self.name_edit.text().strip(),
                    self.tax_number_edit.text().strip(),
                    self.email_edit.text().strip(),
                    self.phone_edit.text().strip(),
                    self.address_edit.text().strip(),
                    self.notes_edit.toPlainText(),
                    self.current_partner_id
                )
            )

        conn.commit()
        conn.close()

        self.load_partners()

    def delete_partner(self):

        if self.current_partner_id is None:
            return

        conn = get_connection()

        conn.execute(
            """
            DELETE FROM partners
            WHERE id = ?
            """,
            (
                self.current_partner_id,
            )
        )

        conn.commit()
        conn.close()

        self.new_partner()

        self.load_partners()

    def load_partners(self):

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
                id,
                name,
                tax_number,
                email,
                phone
            FROM partners
            WHERE taxpayer_id = ?
            ORDER BY name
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
                row["name"] or "",
                row["tax_number"] or "",
                row["email"] or "",
                row["phone"] or ""
            ]

            for col_idx, value in enumerate(values):

                self.table.setItem(
                    row_idx,
                    col_idx,
                    QTableWidgetItem(value)
                )

        self.table.resizeColumnsToContents()

    def load_selected_partner(
        self,
        row,
        column
    ):

        partner_id = int(
            self.table.item(row, 0).text()
        )

        conn = get_connection()

        partner = conn.execute(
            """
            SELECT *
            FROM partners
            WHERE id = ?
            """,
            (
                partner_id,
            )
        ).fetchone()

        conn.close()

        if partner is None:
            return

        self.current_partner_id = partner_id

        self.name_edit.setText(
            partner["name"] or ""
        )

        self.tax_number_edit.setText(
            partner["tax_number"] or ""
        )

        self.email_edit.setText(
            partner["email"] or ""
        )

        self.phone_edit.setText(
            partner["phone"] or ""
        )

        self.address_edit.setText(
            partner["address"] or ""
        )

        self.notes_edit.setPlainText(
            partner["notes"] or ""
        )
