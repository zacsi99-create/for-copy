"""Annual tax parameters and application font size."""
from datetime import datetime
from PySide6.QtCore import Qt, QSignalBlocker
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QGroupBox, QScrollArea, QLabel, QPushButton, QSpinBox, QDoubleSpinBox,
    QMessageBox, QApplication, QAbstractSpinBox)
from database import get_connection

FIELD_GROUPS = [
    ('Bér- és adómentességi paraméterek', [
        ('minimum_wage', 'Minimálbér (Ft/hó)', 0),
        ('guaranteed_wage', 'Garantált bérminimum (Ft/hó)', 0),
        ('annual_exempt_limit', 'Éves adómentes jövedelem (Ft)', 0)]),
    ('Adó- és járulékkulcsok', [
        ('tb_rate', 'TB járulék', 4), ('social_rate', 'Szocho', 4),
        ('income_tax_rate', 'SZJA', 4), ('tax_credit_rate', 'Adójóváírás', 4)]),
    ('Minimum járulékalapok', [
        ('tb_minimum_base_multiplier', 'TB minimumalap szorzó', 4),
        ('social_minimum_base_multiplier', 'Szocho minimumalap szorzó', 4)]),
    ('Családi kedvezmény', [
        ('family_allowance_1_child', '1 gyermek (Ft/hó)', 0),
        ('family_allowance_2_children', '2 gyermek (Ft/hó)', 0),
        ('family_allowance_3_children', '3 vagy több gyermek (Ft/hó)', 0)]),
    ('Egyéb SZJA-kedvezmények', [
        ('young_under_25_monthly_amount', '25 év alatti kedvezmény (Ft/hó)', 0),
        ('mother_under_30_monthly_amount', '30 év alatti anya (Ft/hó)', 0),
        ('personal_allowance_monthly_amount', 'Személyi kedvezmény (Ft/hó)', 0)]),
]

class NoWheelSpinBox(QSpinBox):
    def wheelEvent(self, event):
        event.ignore()

class NoWheelDoubleSpinBox(QDoubleSpinBox):
    def wheelEvent(self, event):
        event.ignore()


def text_only_spin(widget, width):
    widget.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
    widget.setMaximumWidth(width)
    widget.setKeyboardTracking(False)
    return widget

class SettingsWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.year_spin = text_only_spin(NoWheelSpinBox(), 100)
        self.year_spin.setRange(2025, 2100)
        self.year_spin.setValue(max(2025, min(2100, datetime.now().year)))
        self.font_size_spin = text_only_spin(NoWheelSpinBox(), 85)
        self.font_size_spin.setRange(8, 32)
        self.font_size_spin.setValue(12)
        self.fields = {}
        self.create_fields()
        self.create_layout()
        self.connect_signals()
        self.load_font_size()
        self.load_settings()

    def create_number_field(self, name, maximum=999999999999, decimals=0, suffix=''):
        spin = text_only_spin(NoWheelDoubleSpinBox(), 185 if decimals == 0 else 145)
        spin.setRange(0, maximum)
        spin.setDecimals(decimals)
        spin.setGroupSeparatorShown(True)
        if suffix:
            spin.setSuffix(suffix)
        self.fields[name] = spin
        return spin

    def create_fields(self):
        for _, fields in FIELD_GROUPS:
            for name, _, decimals in fields:
                maximum = (10 if 'multiplier' in name else 100) if decimals else 999999999999
                suffix = ' %' if decimals and 'multiplier' not in name else ''
                self.create_number_field(name, maximum, decimals, suffix)

    def create_layout(self):
        layout = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        for title, label, widget in (
            ('Általános beállítások', 'Betűméret (pt)', self.font_size_spin),
            ('Adóév', 'Adóév', self.year_spin),
        ):
            group = QGroupBox(title)
            form = QFormLayout(group)
            form.addRow(label, widget)
            content_layout.addWidget(group)
        for title, entries in FIELD_GROUPS:
            group = QGroupBox(title)
            form = QFormLayout(group)
            for name, label, _ in entries:
                form.addRow(label, self.fields[name])
            content_layout.addWidget(group)
        self.status_label = QLabel('Válassz adóévet.')
        content_layout.addWidget(self.status_label)
        buttons = QHBoxLayout()
        self.load_button = QPushButton('Betöltés')
        self.default_button = QPushButton('Mezők ürítése')
        self.save_button = QPushButton('Mentés')
        for button in (self.load_button, self.default_button, self.save_button):
            buttons.addWidget(button)
        content_layout.addLayout(buttons)
        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)

    def connect_signals(self):
        self.load_button.clicked.connect(self.load_settings)
        self.save_button.clicked.connect(self.save_settings)
        self.default_button.clicked.connect(self.clear_fields)
        self.year_spin.valueChanged.connect(self.load_settings)
        # Font size changes only after saving, not on accidental editing.

    def clear_fields(self):
        for spin in self.fields.values():
            spin.setValue(0)
        self.status_label.setText('A mezők kiürítve. Mentés még nem történt.')

    def load_font_size(self):
        conn = get_connection()
        try:
            try:
                row = conn.execute('SELECT ui_font_size FROM app_settings ORDER BY id DESC LIMIT 1').fetchone()
            except Exception:
                row = None
        finally:
            conn.close()
        if row and row['ui_font_size'] is not None:
            with QSignalBlocker(self.font_size_spin):
                self.font_size_spin.setValue(row['ui_font_size'])
        self.apply_font_size()

    def apply_font_size(self):
        app = QApplication.instance()
        if app is None:
            return
        font = app.font()
        font.setPointSize(self.font_size_spin.value())
        app.setFont(font)
        for widget in app.allWidgets():
            widget_font = widget.font()
            widget_font.setPointSize(self.font_size_spin.value())
            widget.setFont(widget_font)

    def save_font_size(self):
        conn = get_connection()
        try:
            conn.execute('CREATE TABLE IF NOT EXISTS app_settings (id INTEGER PRIMARY KEY AUTOINCREMENT, ui_font_size INTEGER DEFAULT 12)')
            conn.execute('DELETE FROM app_settings')
            conn.execute('INSERT INTO app_settings (ui_font_size) VALUES (?)', (self.font_size_spin.value(),))
            conn.commit()
        finally:
            conn.close()
        self.apply_font_size()

    def load_settings(self, *_):
        year = self.year_spin.value()
        conn = get_connection()
        try:
            row = conn.execute('SELECT * FROM tax_settings WHERE tax_year=?', (year,)).fetchone()
        finally:
            conn.close()
        self.clear_fields()
        if row is None:
            self.status_label.setText(f'{year}: nincs mentett adóparaméter.')
            return
        columns = row.keys()
        for name, spin in self.fields.items():
            if name in columns:
                spin.setValue(row[name] if row[name] is not None else 0)
        self.status_label.setText(f'{year}: adóparaméterek betöltve.')

    def save_settings(self):
        year = self.year_spin.value()
        field_names = list(self.fields)
        values = [self.fields[name].value() for name in field_names]
        conn = get_connection()
        try:
            columns = {row['name'] for row in conn.execute('PRAGMA table_info(tax_settings)').fetchall()}
            missing = [name for name in field_names if name not in columns]
            if missing:
                raise ValueError('Hiányzó adatbázismezők: ' + ', '.join(missing) + '. A database.py sémáját frissíteni kell.')
            names = ', '.join(['tax_year'] + field_names)
            placeholders = ', '.join(['?'] * (len(field_names) + 1))
            updates = ', '.join(f'{name}=excluded.{name}' for name in field_names)
            conn.execute(f'INSERT INTO tax_settings ({names}) VALUES ({placeholders}) ON CONFLICT(tax_year) DO UPDATE SET {updates}', [year] + values)
            conn.commit()
        except Exception as exc:
            conn.rollback()
            QMessageBox.critical(self, 'Mentési hiba', str(exc))
            return
        finally:
            conn.close()
        try:
            self.save_font_size()
        except Exception as exc:
            QMessageBox.warning(self, 'Betűméret mentési hiba', str(exc))
        self.status_label.setText(f'{year}: adóparaméterek mentve.')
        QMessageBox.information(self, 'Mentés', f'A {year}. évi adóparaméterek mentve.')
