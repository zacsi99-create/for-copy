"""Partner-first payment entry for Atalanyado Pro Desktop."""
from decimal import Decimal

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox, QPushButton,
    QTableWidget, QTableWidgetItem, QMessageBox, QLineEdit, QTextEdit,
    QDoubleSpinBox, QDateEdit, QLabel,
)
from database import get_connection
from app_context import get_current_taxpayer_id


class PaymentsWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.current_payment_id = None
        self.partner_combo = QComboBox()
        self.invoice_combo = QComboBox()
        self.invoice_total_label = QLabel()
        self.paid_amount_label = QLabel()
        self.remaining_amount_label = QLabel()
        self.payment_date_edit = QDateEdit()
        self.payment_date_edit.setCalendarPopup(True)
        self.payment_date_edit.setDate(QDate.currentDate())
        self.statement_number_edit = QLineEdit()
        self.statement_date_edit = QDateEdit()
        self.statement_date_edit.setCalendarPopup(True)
        self.statement_date_edit.setDate(QDate.currentDate())
        self.amount_edit = QDoubleSpinBox()
        self.amount_edit.setRange(0, 9999999999)
        self.amount_edit.setDecimals(0)
        self.notes_edit = QTextEdit()
        self.new_button = QPushButton("Új")
        self.save_button = QPushButton("Mentés")
        self.delete_button = QPushButton("Törlés")
        self.refresh_button = QPushButton("Frissítés")
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "ID", "Számla", "Beérkezés", "Összeg", "Kivonat",
            "Kivonat dátum", "Partner", "Státusz",
        ])
        form = QFormLayout()
        form.addRow("Partner", self.partner_combo)
        form.addRow("Számla", self.invoice_combo)
        form.addRow(self.invoice_total_label)
        form.addRow(self.paid_amount_label)
        form.addRow(self.remaining_amount_label)
        form.addRow("Beérkezés dátuma", self.payment_date_edit)
        form.addRow("Kivonat sorszám", self.statement_number_edit)
        form.addRow("Kivonat dátuma", self.statement_date_edit)
        form.addRow("Összeg", self.amount_edit)
        form.addRow("Megjegyzés", self.notes_edit)
        buttons = QHBoxLayout()
        for button in (self.new_button, self.save_button, self.delete_button, self.refresh_button):
            buttons.addWidget(button)
        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(self.table)
        self.setLayout(layout)
        self.partner_combo.currentIndexChanged.connect(self.load_invoices)
        self.invoice_combo.currentIndexChanged.connect(self.refresh_balance)
        self.new_button.clicked.connect(self.new_payment)
        self.save_button.clicked.connect(self.save_payment)
        self.delete_button.clicked.connect(self.delete_payment)
        self.refresh_button.clicked.connect(self.refresh_data)
        self.table.cellClicked.connect(self.load_selected_payment)
        self.refresh_data()

    def get_taxpayer_id(self):
        return get_current_taxpayer_id()

    def refresh_data(self):
        self.current_payment_id = None
        self.load_partners()
        self.load_payments()

    def load_partners(self):
        self.partner_combo.blockSignals(True)
        self.partner_combo.clear()
        taxpayer_id = self.get_taxpayer_id()
        if taxpayer_id is not None:
            conn = get_connection()
            try:
                rows = conn.execute(
                    "SELECT id, name FROM partners WHERE taxpayer_id=? ORDER BY name, id",
                    (taxpayer_id,),
                ).fetchall()
                for row in rows:
                    self.partner_combo.addItem(row["name"], row["id"])
                unassigned = conn.execute(
                    "SELECT 1 FROM invoices WHERE taxpayer_id=? AND partner_id IS NULL LIMIT 1",
                    (taxpayer_id,),
                ).fetchone()
                if unassigned:
                    self.partner_combo.addItem("Partner nélkül", -1)
            finally:
                conn.close()
        self.partner_combo.blockSignals(False)
        self.load_invoices()

    def load_invoices(self, *_):
        previous = self.invoice_combo.currentData()
        self.invoice_combo.blockSignals(True)
        self.invoice_combo.clear()
        taxpayer_id = self.get_taxpayer_id()
        partner_id = self.partner_combo.currentData()
        if taxpayer_id is not None and partner_id is not None:
            conn = get_connection()
            try:
                if partner_id == -1:
                    rows = conn.execute(
                        "SELECT id, invoice_number, status FROM invoices "
                        "WHERE taxpayer_id=? AND partner_id IS NULL ORDER BY invoice_number, id",
                        (taxpayer_id,),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT id, invoice_number, status FROM invoices "
                        "WHERE taxpayer_id=? AND partner_id=? ORDER BY invoice_number, id",
                        (taxpayer_id, partner_id),
                    ).fetchall()
                for row in rows:
                    self.invoice_combo.addItem(
                        f'{row["invoice_number"]} ({row["status"] or "Open"})', row["id"]
                    )
                index = self.invoice_combo.findData(previous)
                if index >= 0:
                    self.invoice_combo.setCurrentIndex(index)
            finally:
                conn.close()
        self.invoice_combo.blockSignals(False)
        self.refresh_balance()

    def _invoice_and_paid(self, conn, invoice_id, taxpayer_id):
        invoice = conn.execute(
            "SELECT id, gross_amount, currency FROM invoices WHERE id=? AND taxpayer_id=?",
            (invoice_id, taxpayer_id),
        ).fetchone()
        if invoice is None:
            return None, Decimal("0")
        row = conn.execute(
            "SELECT COALESCE(SUM(amount),0) AS total_paid FROM invoice_payments WHERE invoice_id=?",
            (invoice_id,),
        ).fetchone()
        return invoice, Decimal(str(row["total_paid"]))

    def refresh_balance(self, *_):
        gross = paid = Decimal("0")
        taxpayer_id = self.get_taxpayer_id()
        invoice_id = self.invoice_combo.currentData()
        if taxpayer_id is not None and invoice_id is not None:
            conn = get_connection()
            try:
                invoice, paid = self._invoice_and_paid(conn, invoice_id, taxpayer_id)
                if invoice:
                    gross = Decimal(str(invoice["gross_amount"]))
            finally:
                conn.close()
        self.invoice_total_label.setText(f"Számla összege: {gross:,.0f} Ft")
        self.paid_amount_label.setText(f"Kifizetve: {paid:,.0f} Ft")
        self.remaining_amount_label.setText(f"Hátralék: {gross - paid:,.0f} Ft")

    def _update_invoice_status(self, conn, invoice_id, taxpayer_id):
        invoice, paid = self._invoice_and_paid(conn, invoice_id, taxpayer_id)
        if invoice is None:
            raise ValueError("A számla nem tartozik az aktív vállalkozóhoz.")
        gross = Decimal(str(invoice["gross_amount"]))
        status = "Open" if paid <= 0 else "Partially Paid" if paid < gross else "Paid"
        conn.execute(
            "UPDATE invoices SET status=? WHERE id=? AND taxpayer_id=?",
            (status, invoice_id, taxpayer_id),
        )

    def update_invoice_status(self, invoice_id):
        taxpayer_id = self.get_taxpayer_id()
        if taxpayer_id is None:
            return
        conn = get_connection()
        try:
            self._update_invoice_status(conn, invoice_id, taxpayer_id)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def new_payment(self):
        self.current_payment_id = None
        self.payment_date_edit.setDate(QDate.currentDate())
        self.statement_date_edit.setDate(QDate.currentDate())
        self.statement_number_edit.clear()
        self.amount_edit.setValue(0)
        self.notes_edit.clear()

    def save_payment(self):
        taxpayer_id = self.get_taxpayer_id()
        invoice_id = self.invoice_combo.currentData()
        if taxpayer_id is None or invoice_id is None:
            QMessageBox.warning(self, "Hiba", "Válassz vállalkozót, partnert és számlát.")
            return
        amount = Decimal(str(self.amount_edit.value()))
        if amount <= 0:
            QMessageBox.warning(self, "Hiba", "A kiegyenlítés összege legyen pozitív.")
            return
        conn = get_connection()
        try:
            invoice, paid = self._invoice_and_paid(conn, invoice_id, taxpayer_id)
            if invoice is None:
                raise ValueError("A számla nem tartozik az aktív vállalkozóhoz.")
            if (invoice["currency"] or "HUF").upper() != "HUF":
                raise ValueError("Devizás számla kiegyenlítése külön ellenőrzést igényel.")
            old_invoice_id = None
            if self.current_payment_id is not None:
                old = conn.execute(
                    "SELECT p.invoice_id, p.amount FROM invoice_payments p "
                    "JOIN invoices i ON i.id=p.invoice_id "
                    "WHERE p.id=? AND i.taxpayer_id=?",
                    (self.current_payment_id, taxpayer_id),
                ).fetchone()
                if old is None:
                    raise ValueError("A kiválasztott kiegyenlítés nem található.")
                old_invoice_id = old["invoice_id"]
                if old_invoice_id == invoice_id:
                    paid -= Decimal(str(old["amount"]))
            if paid + amount > Decimal(str(invoice["gross_amount"])):
                raise ValueError("A számla túlfizetésre kerülne.")
            values = (
                invoice_id, self.payment_date_edit.date().toString("yyyy-MM-dd"),
                float(amount), self.statement_number_edit.text(),
                self.statement_date_edit.date().toString("yyyy-MM-dd"),
                self.notes_edit.toPlainText(),
            )
            if self.current_payment_id is None:
                conn.execute(
                    "INSERT INTO invoice_payments "
                    "(invoice_id,payment_date,amount,statement_number,statement_date,notes) "
                    "VALUES (?,?,?,?,?,?)", values,
                )
            else:
                conn.execute(
                    "UPDATE invoice_payments SET invoice_id=?,payment_date=?,amount=?,"
                    "statement_number=?,statement_date=?,notes=? WHERE id=?",
                    values + (self.current_payment_id,),
                )
            self._update_invoice_status(conn, invoice_id, taxpayer_id)
            if old_invoice_id is not None and old_invoice_id != invoice_id:
                self._update_invoice_status(conn, old_invoice_id, taxpayer_id)
            conn.commit()
        except Exception as exc:
            conn.rollback()
            QMessageBox.warning(self, "Hiba", str(exc))
            return
        finally:
            conn.close()
        self.new_payment()
        self.load_invoices()
        self.load_payments()

    def delete_payment(self):
        if self.current_payment_id is None:
            return
        taxpayer_id = self.get_taxpayer_id()
        if taxpayer_id is None:
            return
        if QMessageBox.question(self, "Megerősítés", "Törlöd a kiválasztott kiegyenlítést?") != QMessageBox.StandardButton.Yes:
            return
        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT p.invoice_id FROM invoice_payments p "
                "JOIN invoices i ON i.id=p.invoice_id "
                "WHERE p.id=? AND i.taxpayer_id=?",
                (self.current_payment_id, taxpayer_id),
            ).fetchone()
            if row is None:
                raise ValueError("A kiegyenlítés nem található az aktív vállalkozónál.")
            conn.execute("DELETE FROM invoice_payments WHERE id=?", (self.current_payment_id,))
            self._update_invoice_status(conn, row["invoice_id"], taxpayer_id)
            conn.commit()
        except Exception as exc:
            conn.rollback()
            QMessageBox.warning(self, "Hiba", str(exc))
            return
        finally:
            conn.close()
        self.new_payment()
        self.load_invoices()
        self.load_payments()

    def load_payments(self):
        taxpayer_id = self.get_taxpayer_id()
        self.table.setRowCount(0)
        if taxpayer_id is None:
            return
        conn = get_connection()
        try:
            rows = conn.execute(
                "SELECT p.id, i.invoice_number, p.payment_date, p.amount, "
                "p.statement_number, p.statement_date, pr.name AS partner_name, i.status "
                "FROM invoice_payments p JOIN invoices i ON p.invoice_id=i.id "
                "LEFT JOIN partners pr ON i.partner_id=pr.id AND pr.taxpayer_id=i.taxpayer_id "
                "WHERE i.taxpayer_id=? ORDER BY p.payment_date DESC, p.id DESC",
                (taxpayer_id,),
            ).fetchall()
        finally:
            conn.close()
        self.table.setRowCount(len(rows))
        for row_idx, row in enumerate(rows):
            values = [
                str(row["id"]), row["invoice_number"] or "", row["payment_date"] or "",
                f'{row["amount"]:,.0f}', row["statement_number"] or "",
                row["statement_date"] or "", row["partner_name"] or "Partner nélkül",
                row["status"] or "",
            ]
            for col_idx, value in enumerate(values):
                self.table.setItem(row_idx, col_idx, QTableWidgetItem(value))
        self.table.resizeColumnsToContents()

    def load_selected_payment(self, row, column):
        item = self.table.item(row, 0)
        if item is None:
            return
        taxpayer_id = self.get_taxpayer_id()
        if taxpayer_id is None:
            return
        conn = get_connection()
        try:
            payment = conn.execute(
                "SELECT p.*, i.partner_id FROM invoice_payments p "
                "JOIN invoices i ON p.invoice_id=i.id "
                "WHERE p.id=? AND i.taxpayer_id=?",
                (int(item.text()), taxpayer_id),
            ).fetchone()
        finally:
            conn.close()
        if payment is None:
            QMessageBox.warning(self, "Hiba", "A kiegyenlítés nem található.")
            return
        partner_key = payment["partner_id"] if payment["partner_id"] is not None else -1
        partner_index = self.partner_combo.findData(partner_key)
        if partner_index < 0:
            QMessageBox.warning(self, "Hiba", "A számla partnere nem választható ki.")
            return
        self.partner_combo.setCurrentIndex(partner_index)
        invoice_index = self.invoice_combo.findData(payment["invoice_id"])
        if invoice_index < 0:
            QMessageBox.warning(self, "Hiba", "A számla nem választható ki.")
            return
        self.invoice_combo.setCurrentIndex(invoice_index)
        self.current_payment_id = payment["id"]
        self.payment_date_edit.setDate(QDate.fromString(payment["payment_date"], "yyyy-MM-dd"))
        if payment["statement_date"]:
            self.statement_date_edit.setDate(QDate.fromString(payment["statement_date"], "yyyy-MM-dd"))
        else:
            self.statement_date_edit.setDate(QDate.currentDate())
        self.amount_edit.setValue(payment["amount"] or 0)
        self.statement_number_edit.setText(payment["statement_number"] or "")
        self.notes_edit.setPlainText(payment["notes"] or "")
        self.refresh_balance()
