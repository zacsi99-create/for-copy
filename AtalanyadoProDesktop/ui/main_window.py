"""Átalányadó Pro Desktop főablak, központi vállalkozóválasztással."""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox, QTabWidget,
)

from database import get_connection
from app_context import set_current_taxpayer_id, get_current_taxpayer_id

from ui.dashboard_widget import DashboardWidget
from ui.taxpayers_widget import TaxpayersWidget
from ui.taxpayer_profile_widget import TaxpayerProfileWidget
from ui.insurance_periods_widget import InsurancePeriodsWidget
from ui.partners_widget import PartnersWidget
from ui.invoices_widget import InvoicesWidget
from ui.payments_widget import PaymentsWidget
from ui.calculator_widget import CalculatorWidget
from ui.revenue_register_widget import RevenueRegisterWidget
from ui.import_widget import ImportWidget
from ui.settings_widget import SettingsWidget


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Átalányadó Pro")
        self.resize(1600, 1000)

        root = QWidget(self)
        layout = QVBoxLayout(root)
        header = QHBoxLayout()
        header.addWidget(QLabel("Aktív vállalkozó:"))
        self.taxpayer_selector = QComboBox()
        header.addWidget(self.taxpayer_selector, 1)
        layout.addLayout(header)

        # A widgetek konstruktorai már használhatják az aktív adózót.
        self._populate_taxpayer_selector()

        self.tabs = QTabWidget()
        self.dashboard_widget = DashboardWidget()
        self.taxpayer_widget = TaxpayersWidget()
        self.taxpayer_profile_widget = TaxpayerProfileWidget()
        self.insurance_periods_widget = InsurancePeriodsWidget()
        self.partners_widget = PartnersWidget()
        self.invoices_widget = InvoicesWidget()
        self.payments_widget = PaymentsWidget()
        self.calculator_widget = CalculatorWidget()
        self.revenue_register_widget = RevenueRegisterWidget()
        self.import_widget = ImportWidget()
        self.settings_widget = SettingsWidget()

        for widget, title in (
            (self.dashboard_widget, "Dashboard"),
            (self.taxpayer_widget, "Adózók"),
            (self.taxpayer_profile_widget, "Adózási profil"),
            (self.insurance_periods_widget, "Biztosítási jogviszonyok"),
            (self.partners_widget, "Partnerek"),
            (self.invoices_widget, "Számlák"),
            (self.payments_widget, "Kiegyenlítések"),
            (self.calculator_widget, "Számítás"),
            (self.revenue_register_widget, "Bevételi nyilvántartás"),
            (self.import_widget, "NAV Import"),
            (self.settings_widget, "Beállítások"),
        ):
            self.tabs.addTab(widget, title)

        layout.addWidget(self.tabs)
        self.setCentralWidget(root)
        self.taxpayer_selector.currentIndexChanged.connect(self.taxpayer_changed)
        self.tabs.currentChanged.connect(self.refresh_current_tab)

    def _populate_taxpayer_selector(self):
        previous = get_current_taxpayer_id()
        conn = get_connection()
        try:
            rows = conn.execute(
                "SELECT id, name FROM taxpayers WHERE active = 1 ORDER BY name"
            ).fetchall()
        finally:
            conn.close()

        self.taxpayer_selector.blockSignals(True)
        try:
            self.taxpayer_selector.clear()
            for row in rows:
                self.taxpayer_selector.addItem(row["name"], row["id"])
            index = self.taxpayer_selector.findData(previous)
            if index >= 0:
                self.taxpayer_selector.setCurrentIndex(index)
        finally:
            self.taxpayer_selector.blockSignals(False)

        set_current_taxpayer_id(self.taxpayer_selector.currentData())

    def load_taxpayers(self):
        """A vállalkozótörzs módosítása után is hívható."""
        self._populate_taxpayer_selector()
        self.refresh_current_tab()

    def taxpayer_changed(self, *args):
        set_current_taxpayer_id(self.taxpayer_selector.currentData())
        self.refresh_current_tab()

    def refresh_current_tab(self, *args):
        widget = self.tabs.currentWidget()
        if widget is None:
            return
        for method_name in (
            "refresh_data", "load_partners", "load_connection",
            "load_profiles", "load_taxpayers",
        ):
            method = getattr(widget, method_name, None)
            if callable(method):
                method()
                break
        if widget is self.import_widget:
            widget.load_logs()

    @staticmethod
    def get_current_taxpayer_id():
        return get_current_taxpayer_id()
