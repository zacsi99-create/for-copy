"""Biztosítási jogviszonyok és szünetelések kezelése adózónként.

Helye: ui/insurance_periods_widget.py
A meglévő insurance_periods.py szolgáltatást használja.
"""
from datetime import date

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox,
    QDateEdit, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QLabel, QMessageBox, QGroupBox, QSpinBox,
)

from app_context import get_current_taxpayer_id
from database import get_connection
from insurance_periods import InsurancePeriods


STATUS_LABELS = {
    "MAIN": "Főállású",
    "SECONDARY": "36 órás munkaviszony",
    "STUDENT": "Nappali tagozatos hallgató",
    "PENSIONER": "Nyugdíjas",
    "SUSPENDED": "Szünetelés",
}
MONTHS = (
    "Január", "Február", "Március", "Április", "Május", "Június",
    "Július", "Augusztus", "Szeptember", "Október", "November", "December",
)


class InsurancePeriodsWidget(QWidget):
    """Az aktív vállalkozó jogviszonyait rögzíti, napokra bontva ellenőrzi."""

    def __init__(self):
        super().__init__()
        self.loaded_taxpayer_id = None
        self.year_spin = QSpinBox()
        self.year_spin.setRange(2020, 2100)
        self.year_spin.setValue(date.today().year)
        self.from_date = QDateEdit()
        self.to_date = QDateEdit()
        for edit in (self.from_date, self.to_date):
            edit.setCalendarPopup(True)
            edit.setDisplayFormat("yyyy-MM-dd")
        self.from_date.setDate(QDate(self.year_spin.value(), 1, 1))
        self.to_date.setDate(QDate(self.year_spin.value(), 12, 31))
        self.status_combo = QComboBox()
        for key, label in STATUS_LABELS.items():
            self.status_combo.addItem(label, key)
        self.notes_edit = QLineEdit()
        self.notes_edit.setPlaceholderText("Opcionális megjegyzés")
        self.add_button = QPushButton("Időszak rögzítése")
        self.delete_button = QPushButton("Kijelölt időszak törlése")
        self.refresh_button = QPushButton("Frissítés")
        self.taxpayer_label = QLabel("Aktív vállalkozó: nincs kiválasztva")
        self.validation_label = QLabel("Nincs ellenőrzött időszak.")
        self.validation_label.setWordWrap(True)
        self.period_table = QTableWidget(0, 5)
        self.period_table.setHorizontalHeaderLabels(
            ["ID", "Kezdete", "Vége", "Jogviszony", "Megjegyzés"]
        )
        self.month_table = QTableWidget(0, 7)
        self.month_table.setHorizontalHeaderLabels([
            "Hónap", "Főállás", "Mellékállás", "Nappali", "Nyugdíjas",
            "Szünetelés", "Hiányzó nap",
        ])
        for table in (self.period_table, self.month_table):
            table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
            table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
            table.setAlternatingRowColors(True)
            table.horizontalHeader().setStretchLastSection(True)
        self.period_table.itemSelectionChanged.connect(self._selection_changed)
        self.delete_button.setEnabled(False)

        controls = QHBoxLayout()
        controls.addWidget(QLabel("Adóév:"))
        controls.addWidget(self.year_spin)
        controls.addWidget(self.refresh_button)
        controls.addStretch()
        form = QFormLayout()
        form.addRow("Kezdete", self.from_date)
        form.addRow("Vége", self.to_date)
        form.addRow("Jogviszony", self.status_combo)
        form.addRow("Megjegyzés", self.notes_edit)
        buttons = QHBoxLayout()
        buttons.addWidget(self.add_button)
        buttons.addWidget(self.delete_button)
        group = QGroupBox("Jogviszony rögzítése")
        group_layout = QVBoxLayout(group)
        group_layout.addLayout(form)
        group_layout.addLayout(buttons)
        layout = QVBoxLayout(self)
        layout.addWidget(self.taxpayer_label)
        layout.addLayout(controls)
        layout.addWidget(group)
        layout.addWidget(QLabel("Rögzített időszakok"))
        layout.addWidget(self.period_table)
        layout.addWidget(self.validation_label)
        layout.addWidget(QLabel("Havi napok összesítése"))
        layout.addWidget(self.month_table)
        self.add_button.clicked.connect(self.add_period)
        self.delete_button.clicked.connect(self.delete_period)
        self.refresh_button.clicked.connect(self.refresh_data)
        self.year_spin.valueChanged.connect(self._year_changed)
        self.refresh_data()

    def _service(self):
        taxpayer_id = get_current_taxpayer_id()
        if taxpayer_id is None:
            raise ValueError("Nincs aktív vállalkozó.")
        return InsurancePeriods(taxpayer_id, self.year_spin.value())

    def _year_changed(self, year):
        self.from_date.setDate(QDate(year, 1, 1))
        self.to_date.setDate(QDate(year, 12, 31))
        self.refresh_data()

    def _selection_changed(self):
        self.delete_button.setEnabled(bool(self.period_table.selectedItems()))

    @staticmethod
    def _fill(table, rows):
        table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for col_index, value in enumerate(row):
                table.setItem(row_index, col_index, QTableWidgetItem(str(value if value is not None else "")))
        table.resizeColumnsToContents()

    def _clear(self):
        self.period_table.setRowCount(0)
        self.month_table.setRowCount(0)
        self.delete_button.setEnabled(False)
        self.validation_label.setText("Nincs ellenőrzött időszak.")

    def refresh_data(self, *args):
        self._clear()
        taxpayer_id = get_current_taxpayer_id()
        self.loaded_taxpayer_id = taxpayer_id
        if taxpayer_id is None:
            self.taxpayer_label.setText("Aktív vállalkozó: nincs kiválasztva")
            return
        try:
            conn = get_connection()
            try:
                row = conn.execute("SELECT name FROM taxpayers WHERE id=?", (taxpayer_id,)).fetchone()
            finally:
                conn.close()
            self.taxpayer_label.setText(
                f"Aktív vállalkozó: {row['name'] if row else 'Ismeretlen'} | {self.year_spin.value()}"
            )
            service = self._service()
            periods = service.get_periods()
            self._fill(self.period_table, [
                (r["id"], r["date_from"], r["date_to"],
                 STATUS_LABELS.get(r["insurance_status"], r["insurance_status"]),
                 r.get("notes") or "") for r in periods
            ])
            validation = service.validate_year()
            self._fill(self.month_table, [
                (MONTHS[m - 1], d["main_days"], d["secondary_days"],
                 d["student_days"], d["pensioner_days"],
                 d["suspended_days"], d["unassigned_days"])
                for m, d in validation["monthly_details"].items()
            ])
            if validation["valid"]:
                self.validation_label.setText(
                    "Az év minden napjához tartozik jogviszony vagy szünetelés. "
                    "Ez még nem igazolja a járulékszámítás helyességét."
                )
            else:
                months = ", ".join(MONTHS[m - 1] for m in validation["missing_months"])
                self.validation_label.setText("Hiányos időszakok: " + months)
        except Exception as exc:
            QMessageBox.critical(self, "Jogviszonyok betöltési hibája", str(exc))

    def add_period(self):
        if self.loaded_taxpayer_id != get_current_taxpayer_id():
            QMessageBox.warning(self, "Vállalkozóváltás", "Előbb frissítsd a képernyőt.")
            return
        start = self.from_date.date().toString("yyyy-MM-dd")
        end = self.to_date.date().toString("yyyy-MM-dd")
        if start > end:
            QMessageBox.warning(self, "Hibás dátum", "A kezdődátum későbbi a záródátumnál.")
            return
        try:
            self._service().add_period(
                start, end, self.status_combo.currentData(), self.notes_edit.text().strip()
            )
            self.notes_edit.clear()
            self.refresh_data()
        except Exception as exc:
            QMessageBox.critical(self, "Jogviszony mentési hiba", str(exc))

    def delete_period(self):
        row = self.period_table.currentRow()
        if row < 0 or self.period_table.item(row, 0) is None:
            return
        if self.loaded_taxpayer_id != get_current_taxpayer_id():
            QMessageBox.warning(self, "Vállalkozóváltás", "Előbb frissítsd a képernyőt.")
            return
        period_id = int(self.period_table.item(row, 0).text())
        answer = QMessageBox.question(
            self, "Törlés megerősítése", "Törlöd a kijelölt biztosítási időszakot?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self._service().delete_period(period_id)
            self.refresh_data()
        except Exception as exc:
            QMessageBox.critical(self, "Törlési hiba", str(exc))
