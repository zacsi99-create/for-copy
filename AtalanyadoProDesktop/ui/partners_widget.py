"""Partner management with taxpayer isolation and tax-number validation."""
import re
import sqlite3

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit,
    QPushButton, QMessageBox, QTextEdit, QTableWidget, QTableWidgetItem,
)
from database import get_connection
from app_context import get_current_taxpayer_id


def normalize_tax_number(value):
    value = value.strip().upper().replace(' ', '')
    if re.fullmatch(r'\d{8}-?\d-?\d{2}', value):
        digits = value.replace('-', '')
        return f'{digits[:8]}-{digits[8]}-{digits[9:]}'
    return value


def validate_tax_number(value):
    value = normalize_tax_number(value)
    if not value:
        raise ValueError('Az adószám kötelező.')
    if re.fullmatch(r'\d{8}-\d-\d{2}', value):
        first = value[:8]
        check = sum(int(d) * w for d, w in zip(first[:7], (9, 7, 3, 1, 9, 7, 3))) % 10
        if check != int(first[7]):
            raise ValueError('Hibás magyar adószám-ellenőrzőszám.')
        if value[9] not in '12345':
            raise ValueError('Érvénytelen magyar áfakód.')
        if value[11:] == '00':
            raise ValueError('Érvénytelen területi kód.')
        return value
    if re.fullmatch(r'HU\d{8}', value):
        check = sum(int(d) * w for d, w in zip(value[2:9], (9, 7, 3, 1, 9, 7, 3))) % 10
        if check != int(value[9]):
            raise ValueError('Hibás magyar közösségi adószám.')
        return value
    if re.fullmatch(r'[A-Z]{2}[A-Z0-9]{2,12}', value) and not value.startswith('HU'):
        # Format check only; no VIES verification.
        return value
    raise ValueError('Hibás adószámformátum. Magyar példa: 12345678-1-42; külföldi: országkód + azonosító.')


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
        self.new_button = QPushButton('Új')
        self.save_button = QPushButton('Mentés')
        self.delete_button = QPushButton('Törlés')
        self.refresh_button = QPushButton('Frissítés')
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(['ID', 'Partner', 'Adószám', 'Email', 'Telefon'])
        form = QFormLayout()
        for label, widget in (
            ('Partner neve *', self.name_edit), ('Adószám *', self.tax_number_edit),
            ('Email', self.email_edit), ('Telefon', self.phone_edit),
            ('Cím', self.address_edit), ('Megjegyzés', self.notes_edit),
        ):
            form.addRow(label, widget)
        buttons = QHBoxLayout()
        for button in (self.new_button, self.save_button, self.delete_button, self.refresh_button):
            buttons.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(self.table)
        self.new_button.clicked.connect(self.new_partner)
        self.save_button.clicked.connect(self.save_partner)
        self.delete_button.clicked.connect(self.delete_partner)
        self.refresh_button.clicked.connect(self.load_partners)
        self.table.cellClicked.connect(self.load_selected_partner)
        self.load_partners()

    def get_taxpayer_id(self):
        return get_current_taxpayer_id()

    def new_partner(self):
        self.current_partner_id = None
        for field in (self.name_edit, self.tax_number_edit, self.email_edit,
                      self.phone_edit, self.address_edit):
            field.clear()
        self.notes_edit.clear()
        self.table.clearSelection()

    def save_partner(self):
        taxpayer_id = self.get_taxpayer_id()
        if taxpayer_id is None:
            QMessageBox.warning(self, 'Hiba', 'Nincs aktív vállalkozó.')
            return
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, 'Hiba', 'A partner neve kötelező.')
            return
        try:
            tax_number = validate_tax_number(self.tax_number_edit.text())
        except ValueError as exc:
            QMessageBox.warning(self, 'Hibás adószám', str(exc))
            return
        conn = get_connection()
        try:
            # Compare normalized forms, including older records with missing hyphens/spaces.
            others = conn.execute(
                'SELECT id, tax_number FROM partners WHERE taxpayer_id=? AND (? IS NULL OR id<>?)',
                (taxpayer_id, self.current_partner_id, self.current_partner_id),
            ).fetchall()
            if any(normalize_tax_number(row['tax_number'] or '') == tax_number for row in others):
                raise ValueError('Ezzel az adószámmal már létezik partner ennél a vállalkozónál.')
            values = (name, tax_number, self.email_edit.text().strip(),
                      self.phone_edit.text().strip(), self.address_edit.text().strip(),
                      self.notes_edit.toPlainText())
            if self.current_partner_id is None:
                conn.execute(
                    'INSERT INTO partners (taxpayer_id,name,tax_number,email,phone,address,notes) '
                    'VALUES (?,?,?,?,?,?,?)', (taxpayer_id,) + values,
                )
            else:
                cursor = conn.execute(
                    'UPDATE partners SET name=?,tax_number=?,email=?,phone=?,address=?,notes=? '
                    'WHERE id=? AND taxpayer_id=?',
                    values + (self.current_partner_id, taxpayer_id),
                )
                if cursor.rowcount != 1:
                    raise ValueError('A partner nem található az aktív vállalkozónál.')
            conn.commit()
        except (ValueError, sqlite3.Error) as exc:
            conn.rollback()
            QMessageBox.warning(self, 'Mentési hiba', str(exc))
            return
        finally:
            conn.close()
        self.new_partner()
        self.load_partners()

    def delete_partner(self):
        taxpayer_id = self.get_taxpayer_id()
        if taxpayer_id is None or self.current_partner_id is None:
            return
        if QMessageBox.question(self, 'Megerősítés', 'Biztosan törlöd a partnert?') != QMessageBox.StandardButton.Yes:
            return
        conn = get_connection()
        try:
            used = conn.execute(
                'SELECT 1 FROM invoices WHERE taxpayer_id=? AND partner_id=? LIMIT 1',
                (taxpayer_id, self.current_partner_id),
            ).fetchone()
            if used:
                raise ValueError('A partnerhez számla tartozik, ezért nem törölhető.')
            conn.execute('DELETE FROM partners WHERE id=? AND taxpayer_id=?',
                         (self.current_partner_id, taxpayer_id))
            conn.commit()
        except (ValueError, sqlite3.Error) as exc:
            conn.rollback()
            QMessageBox.warning(self, 'Törlési hiba', str(exc))
            return
        finally:
            conn.close()
        self.new_partner()
        self.load_partners()

    def load_partners(self):
        taxpayer_id = self.get_taxpayer_id()
        self.table.setRowCount(0)
        self.current_partner_id = None
        if taxpayer_id is None:
            return
        conn = get_connection()
        try:
            rows = conn.execute(
                'SELECT id,name,tax_number,email,phone FROM partners '
                'WHERE taxpayer_id=? ORDER BY name', (taxpayer_id,),
            ).fetchall()
        finally:
            conn.close()
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, value in enumerate((str(row['id']), row['name'] or '',
                                       row['tax_number'] or '', row['email'] or '',
                                       row['phone'] or '')):
                self.table.setItem(i, j, QTableWidgetItem(value))
        # Do not reset manually adjusted column widths on refresh.

    def load_selected_partner(self, row, column):
        item = self.table.item(row, 0)
        taxpayer_id = self.get_taxpayer_id()
        if item is None or taxpayer_id is None:
            return
        conn = get_connection()
        try:
            partner = conn.execute(
                'SELECT * FROM partners WHERE id=? AND taxpayer_id=?',
                (int(item.text()), taxpayer_id),
            ).fetchone()
        finally:
            conn.close()
        if partner is None:
            return
        self.current_partner_id = partner['id']
        for widget, key in ((self.name_edit, 'name'), (self.tax_number_edit, 'tax_number'),
                            (self.email_edit, 'email'), (self.phone_edit, 'phone'),
                            (self.address_edit, 'address')):
            widget.setText(partner[key] or '')
        self.notes_edit.setPlainText(partner['notes'] or '')
