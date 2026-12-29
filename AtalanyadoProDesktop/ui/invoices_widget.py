"""Invoice editor, with Hungarian presentation and guarded editing."""
import sqlite3
from PySide6.QtCore import QDate, QSettings, Qt
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QPushButton, QMessageBox, QTableWidget, QTableWidgetItem,
    QComboBox, QDoubleSpinBox, QTextEdit, QDateEdit)
from database import get_connection
from app_context import get_current_taxpayer_id

STATUSES = {'Open':'Nyitott', 'Partially Paid':'Részben kiegyenlített',
            'Paid':'Kiegyenlített', 'Cancelled':'Sztornózott',
            'Overpaid':'Túlfizetett'}

def display_amount(value):
    return f'{float(value or 0):,.0f}'.replace(',', ' ')

class InvoicesWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.current_invoice_id = None
        self.partner_combo = QComboBox()
        self.invoice_number_edit = QLineEdit()
        self.invoice_date_edit = QDateEdit()
        self.invoice_date_edit.setCalendarPopup(True)
        self.due_date_edit = QDateEdit()
        self.due_date_edit.setCalendarPopup(True)
        for widget in (self.invoice_date_edit, self.due_date_edit):
            widget.setDate(QDate.currentDate())
            widget.setMaximumWidth(145)
            widget.setDisplayFormat('yyyy.MM.dd.')
        self.gross_amount_edit = QDoubleSpinBox()
        self.gross_amount_edit.setRange(0, 9999999999)
        self.gross_amount_edit.setDecimals(0)
        self.gross_amount_edit.setGroupSeparatorShown(True)
        self.gross_amount_edit.setMaximumWidth(200)
        self.currency_combo = QComboBox()
        self.currency_combo.addItems(['HUF', 'EUR', 'USD'])
        self.status_combo = QComboBox()
        for code, label in STATUSES.items():
            if code != 'Overpaid':
                self.status_combo.addItem(label, code)
        self.notes_edit = QTextEdit()
        self.new_button = QPushButton('Új')
        self.save_button = QPushButton('Mentés')
        self.delete_button = QPushButton('Törlés')
        self.refresh_button = QPushButton('Frissítés')
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(['ID', 'Számlaszám', 'Partner', 'Dátum', 'Összeg', 'Státusz', 'Pénznem'])
        form = QFormLayout()
        for label, widget in (
            ('Partner', self.partner_combo), ('Számlaszám', self.invoice_number_edit),
            ('Számla dátuma', self.invoice_date_edit), ('Fizetési határidő', self.due_date_edit),
            ('Bruttó összeg', self.gross_amount_edit), ('Pénznem', self.currency_combo),
            ('Státusz', self.status_combo), ('Megjegyzés', self.notes_edit)):
            form.addRow(label, widget)
        buttons = QHBoxLayout()
        for button in (self.new_button, self.save_button, self.delete_button, self.refresh_button):
            buttons.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(self.table)
        self.new_button.clicked.connect(self.new_invoice)
        self.save_button.clicked.connect(self.save_invoice)
        self.delete_button.clicked.connect(self.delete_invoice)
        self.refresh_button.clicked.connect(self.refresh_data)
        self.table.cellClicked.connect(self.load_selected_invoice)
        self.table.horizontalHeader().sectionResized.connect(self.remember_columns)
        self._loading_columns = False
        self.restore_columns()
        self.refresh_data()

    def get_taxpayer_id(self):
        return get_current_taxpayer_id()

    def remember_columns(self, *_):
        if not self._loading_columns:
            QSettings('AtalanyadoPro', 'Desktop').setValue('invoices/header', self.table.horizontalHeader().saveState())

    def restore_columns(self):
        state = QSettings('AtalanyadoPro', 'Desktop').value('invoices/header')
        if state is not None:
            self._loading_columns = True
            try:
                self.table.horizontalHeader().restoreState(state)
            finally:
                self._loading_columns = False

    def refresh_data(self):
        self.new_invoice()
        self.load_partners()
        self.load_invoices()

    def load_partners(self):
        self.partner_combo.clear()
        taxpayer_id = self.get_taxpayer_id()
        if taxpayer_id is None:
            return
        conn = get_connection()
        try:
            rows = conn.execute('SELECT id,name FROM partners WHERE taxpayer_id=? ORDER BY name', (taxpayer_id,)).fetchall()
        finally:
            conn.close()
        for row in rows:
            self.partner_combo.addItem(row['name'], row['id'])

    def new_invoice(self):
        self.current_invoice_id = None
        self.table.clearSelection()
        self.partner_combo.setCurrentIndex(-1)
        self.invoice_number_edit.clear()
        self.invoice_date_edit.setDate(QDate.currentDate())
        self.due_date_edit.setDate(QDate.currentDate())
        self.gross_amount_edit.setValue(0)
        self.currency_combo.setCurrentText('HUF')
        self.status_combo.setCurrentIndex(self.status_combo.findData('Open'))
        self.notes_edit.clear()

    def save_invoice(self):
        taxpayer_id = self.get_taxpayer_id()
        partner_id = self.partner_combo.currentData()
        number = self.invoice_number_edit.text().strip()
        if taxpayer_id is None or partner_id is None:
            QMessageBox.warning(self, 'Hiba', 'Válassz aktív vállalkozót és partnert.')
            return
        if not number or self.gross_amount_edit.value() <= 0:
            QMessageBox.warning(self, 'Hiba', 'A számlaszám és a pozitív bruttó összeg kötelező.')
            return
        if self.due_date_edit.date() < self.invoice_date_edit.date():
            QMessageBox.warning(self, 'Hiba', 'A fizetési határidő nem lehet korábbi a számla dátumánál.')
            return
        conn = get_connection()
        try:
            partner = conn.execute('SELECT 1 FROM partners WHERE id=? AND taxpayer_id=?', (partner_id, taxpayer_id)).fetchone()
            if partner is None:
                raise ValueError('A partner nem tartozik az aktív vállalkozóhoz.')
            values = (partner_id, number, self.invoice_date_edit.date().toString('yyyy-MM-dd'),
                      self.due_date_edit.date().toString('yyyy-MM-dd'),
                      self.gross_amount_edit.value(), self.currency_combo.currentText(),
                      self.status_combo.currentData(), self.notes_edit.toPlainText())
            if self.current_invoice_id is None:
                conn.execute('INSERT INTO invoices (taxpayer_id,partner_id,invoice_number,invoice_date,due_date,gross_amount,currency,status,notes) VALUES (?,?,?,?,?,?,?,?,?)',
                             (taxpayer_id,) + values)
            else:
                old = conn.execute('SELECT 1 FROM invoice_payments WHERE invoice_id=? LIMIT 1', (self.current_invoice_id,)).fetchone()
                if old:
                    raise ValueError('Kiegyenlítéssel rendelkező számla módosítása itt nem engedélyezett.')
                cursor = conn.execute('UPDATE invoices SET partner_id=?,invoice_number=?,invoice_date=?,due_date=?,gross_amount=?,currency=?,status=?,notes=? WHERE id=? AND taxpayer_id=?',
                                      values + (self.current_invoice_id, taxpayer_id))
                if cursor.rowcount != 1:
                    raise ValueError('A számla nem található az aktív vállalkozónál.')
            conn.commit()
        except (sqlite3.Error, ValueError) as exc:
            conn.rollback()
            QMessageBox.warning(self, 'Mentési hiba', str(exc))
            return
        finally:
            conn.close()
        self.new_invoice()
        self.load_invoices()

    def delete_invoice(self):
        taxpayer_id = self.get_taxpayer_id()
        if taxpayer_id is None or self.current_invoice_id is None:
            return
        if QMessageBox.question(self, 'Megerősítés', 'Biztosan törlöd a számlát?') != QMessageBox.StandardButton.Yes:
            return
        conn = get_connection()
        try:
            payment = conn.execute('SELECT 1 FROM invoice_payments WHERE invoice_id=? LIMIT 1', (self.current_invoice_id,)).fetchone()
            if payment:
                raise ValueError('Kiegyenlítéssel rendelkező számla nem törölhető.')
            conn.execute('DELETE FROM invoices WHERE id=? AND taxpayer_id=?', (self.current_invoice_id, taxpayer_id))
            conn.commit()
        except (sqlite3.Error, ValueError) as exc:
            conn.rollback()
            QMessageBox.warning(self, 'Törlési hiba', str(exc))
            return
        finally:
            conn.close()
        self.new_invoice()
        self.load_invoices()

    def load_invoices(self):
        taxpayer_id = self.get_taxpayer_id()
        self.table.setRowCount(0)
        if taxpayer_id is None:
            return
        conn = get_connection()
        try:
            rows = conn.execute('SELECT i.id,i.invoice_number,p.name AS partner_name,i.invoice_date,i.gross_amount,i.status,i.currency FROM invoices i LEFT JOIN partners p ON p.id=i.partner_id AND p.taxpayer_id=i.taxpayer_id WHERE i.taxpayer_id=? ORDER BY i.invoice_date DESC,i.id DESC', (taxpayer_id,)).fetchall()
        finally:
            conn.close()
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            values = (str(row['id']), row['invoice_number'] or '', row['partner_name'] or '',
                      row['invoice_date'] or '', display_amount(row['gross_amount']),
                      STATUSES.get(row['status'], row['status'] or ''), row['currency'] or '')
            for j, value in enumerate(values):
                item = QTableWidgetItem(value)
                if j == 4:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(i, j, item)

    def load_selected_invoice(self, row, column):
        item = self.table.item(row, 0)
        taxpayer_id = self.get_taxpayer_id()
        if item is None or taxpayer_id is None:
            return
        conn = get_connection()
        try:
            invoice = conn.execute('SELECT * FROM invoices WHERE id=? AND taxpayer_id=?', (int(item.text()), taxpayer_id)).fetchone()
        finally:
            conn.close()
        if invoice is None:
            return
        self.current_invoice_id = invoice['id']
        self.partner_combo.setCurrentIndex(self.partner_combo.findData(invoice['partner_id']))
        self.invoice_number_edit.setText(invoice['invoice_number'] or '')
        for widget, field in ((self.invoice_date_edit, 'invoice_date'), (self.due_date_edit, 'due_date')):
            date = QDate.fromString(invoice[field] or '', 'yyyy-MM-dd')
            widget.setDate(date if date.isValid() else QDate.currentDate())
        self.gross_amount_edit.setValue(invoice['gross_amount'] or 0)
        self.currency_combo.setCurrentText(invoice['currency'] or 'HUF')
        index = self.status_combo.findData(invoice['status'] or 'Open')
        self.status_combo.setCurrentIndex(index if index >= 0 else 0)
        self.notes_edit.setPlainText(invoice['notes'] or '')
