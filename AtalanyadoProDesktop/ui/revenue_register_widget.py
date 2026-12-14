"""Bevételi nyilvántartás: a számlák kiegyenlítései alapján."""
from datetime import date
from decimal import Decimal, InvalidOperation

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox, QSpinBox,
    QPushButton, QLabel, QTableWidget, QTableWidgetItem, QMessageBox,
    QTabWidget, QHeaderView,
)

from app_context import get_current_taxpayer_id
from database import get_connection
from revenue_reconciliation import RevenueReconciliation


MONTHS = (
    "Január", "Február", "Március", "Április", "Május", "Június",
    "Július", "Augusztus", "Szeptember", "Október", "November", "December",
)


def display_amount(value):
    """Szóközös ezres tagolás csak a képernyőn."""
    try:
        number = Decimal(str(value if value is not None else 0))
        if not number.is_finite():
            return "Hibás összeg"
        if number == number.to_integral_value():
            return f"{int(number):,}".replace(",", " ")
        return f"{number:,.2f}".replace(",", " ")
    except (ValueError, InvalidOperation, TypeError):
        return "Hibás összeg"


class RevenueRegisterWidget(QWidget):
    """Csak olvas: nem könyvel és nem módosít számlát vagy kiegyenlítést."""

    def __init__(self):
        super().__init__()
        self.loaded_taxpayer_id = None
        self.year_spin = QSpinBox()
        self.year_spin.setRange(2020, 2100)
        self.year_spin.setValue(date.today().year)
        self.refresh_button = QPushButton("Frissítés")
        self.taxpayer_label = QLabel("Aktív vállalkozó: nincs kiválasztva")
        self.summary_label = QLabel("Nincs betöltött adat.")
        self.warning_label = QLabel(
            "A kimutatás egyeztetési célú, nem hitelesített adóbevallási adat."
        )
        self.warning_label.setWordWrap(True)

        self.month_table = self._table(("Hónap", "Beérkezett bevétel (Ft)"))
        self.invoice_table = self._table((
            "Számla ID", "Számlaszám", "Partner", "Pénznem",
            "Számla összege", "Kiegyenlítve", "Hátralék", "Állapot",
        ))
        self.payment_table = self._table((
            "Számlaszám", "Beérkezés dátuma", "Összeg", "Kivonatszám",
            "Kivonat dátuma",
        ))
        self.review_table = self._table(("Számlaszám", "Ellenőrzési probléma"))

        controls = QHBoxLayout()
        controls.addWidget(QLabel("Adóév:"))
        controls.addWidget(self.year_spin)
        controls.addWidget(self.refresh_button)
        controls.addStretch()

        tabs = QTabWidget()
        tabs.addTab(self.month_table, "Havi bevételek")
        tabs.addTab(self.invoice_table, "Számlaegyenlegek")
        tabs.addTab(self.payment_table, "Kiegyenlítések")
        tabs.addTab(self.review_table, "Ellenőrzendő")

        layout = QVBoxLayout(self)
        layout.addWidget(self.taxpayer_label)
        layout.addLayout(controls)
        layout.addWidget(self.summary_label)
        layout.addWidget(self.warning_label)
        layout.addWidget(tabs)

        self.refresh_button.clicked.connect(self.refresh_data)
        self.year_spin.valueChanged.connect(self.refresh_data)
        self.refresh_data()

    @staticmethod
    def _table(headers):
        table = QTableWidget()
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(True)
        table.horizontalHeader().setStretchLastSection(True)
        return table

    @staticmethod
    def _fill(table, rows, numeric_columns=()):
        table.setSortingEnabled(False)
        table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for col_index, value in enumerate(row):
                item = QTableWidgetItem(str(value if value is not None else ""))
                if col_index in numeric_columns:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                table.setItem(row_index, col_index, item)
        table.resizeColumnsToContents()
        table.setSortingEnabled(True)

    def _clear(self):
        for table in (self.month_table, self.invoice_table, self.payment_table, self.review_table):
            table.setRowCount(0)
        self.summary_label.setText("Nincs betöltött adat.")

    def _load_payment_rows(self, taxpayer_id, year):
        conn = get_connection()
        try:
            records = conn.execute(
                """
                SELECT i.invoice_number, p.payment_date, p.amount,
                       p.statement_number, p.statement_date
                FROM invoice_payments AS p
                JOIN invoices AS i ON i.id = p.invoice_id
                WHERE i.taxpayer_id = ?
                  AND p.payment_date >= ? AND p.payment_date < ?
                ORDER BY p.payment_date, p.id
                """,
                (taxpayer_id, f"{year}-01-01", f"{year + 1}-01-01"),
            ).fetchall()
            return [dict(record) for record in records]
        finally:
            conn.close()

    def _taxpayer_name(self, taxpayer_id):
        conn = get_connection()
        try:
            row = conn.execute("SELECT name FROM taxpayers WHERE id=?", (taxpayer_id,)).fetchone()
            return row["name"] if row else "Ismeretlen vállalkozó"
        finally:
            conn.close()

    def refresh_data(self, *args):
        taxpayer_id = get_current_taxpayer_id()
        self._clear()
        if taxpayer_id is None:
            self.taxpayer_label.setText("Aktív vállalkozó: nincs kiválasztva")
            return
        year = self.year_spin.value()
        try:
            name = self._taxpayer_name(taxpayer_id)
            summary = RevenueReconciliation(taxpayer_id, year).reconcile()
            payments = self._load_payment_rows(taxpayer_id, year)
            self.taxpayer_label.setText(f"Aktív vállalkozó: {name} | Adóév: {year}")
            self.summary_label.setText(
                f"Beérkezett összeg: {display_amount(summary['annual_revenue'])} Ft  |  "
                f"Számlák: {summary['total_invoices']}  |  "
                f"Nyitott: {summary['open_invoices']}  |  "
                f"Részben fizetett: {summary['partial_invoices']}  |  "
                f"Ellenőrzendő: {summary['review_invoices']}"
            )
            self._fill(self.month_table, [
                (MONTHS[m - 1], display_amount(summary["monthly_revenues"].get(m, 0)))
                for m in range(1, 13)
            ], (1,))
            self._fill(self.invoice_table, [
                (r["invoice_id"], r["invoice_number"], r["partner_name"], r["currency"],
                 display_amount(r["gross_amount"]), display_amount(r["paid_amount"]),
                 display_amount(r["remaining_amount"]), r["status"])
                for r in summary["results"]
            ], (4, 5, 6))
            self._fill(self.payment_table, [
                (r["invoice_number"], r["payment_date"], display_amount(r["amount"]),
                 r["statement_number"] or "", r["statement_date"] or "")
                for r in payments
            ], (2,))
            self._fill(self.review_table, [
                (r["invoice_number"], issue)
                for r in summary["results"] for issue in r["issues"]
            ])
            self.loaded_taxpayer_id = taxpayer_id
        except Exception as ex:
            self._clear()
            QMessageBox.critical(self, "Bevételi nyilvántartás hiba", str(ex))
