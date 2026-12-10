from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QTabWidget
)

from database import get_connection
from app_context import set_current_taxpayer_id

from ui.dashboard_widget import DashboardWidget
from ui.taxpayers_widget import TaxpayersWidget
from ui.taxpayer_profile_widget import TaxpayerProfileWidget
from ui.partners_widget import PartnersWidget
from ui.invoices_widget import InvoicesWidget
from ui.payments_widget import PaymentsWidget
from ui.calculator_widget import CalculatorWidget
from ui.import_widget import ImportWidget
from ui.settings_widget import SettingsWidget


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Átalányadó Pro")
        self.resize(1600, 1000)

        root = QWidget()
        layout = QVBoxLayout(root)

        top_layout = QHBoxLayout()

        top_layout.addWidget(
            QLabel("Aktív vállalkozó:")
        )

        self.taxpayer_selector = QComboBox()
        top_layout.addWidget(self.taxpayer_selector)

        layout.addLayout(top_layout)

        self.tabs = QTabWidget()

        self.dashboard_widget = DashboardWidget()
        self.taxpayer_widget = TaxpayersWidget()
        self.taxpayer_profile_widget = TaxpayerProfileWidget()
        self.partners_widget = PartnersWidget()
        self.invoices_widget = InvoicesWidget()
        self.payments_widget = PaymentsWidget()
        self.calculator_widget = CalculatorWidget()
        self.import_widget = ImportWidget()
        self.settings_widget = SettingsWidget()

        widgets = [
            (self.dashboard_widget, "Dashboard"),
            (self.taxpayer_widget, "Adózók"),
            (self.taxpayer_profile_widget, "Adózási profil"),
            (self.partners_widget, "Partnerek"),
            (self.invoices_widget, "Számlák"),
            (self.payments_widget, "Kifizetések"),
            (self.calculator_widget, "Számítás"),
            (self.import_widget, "NAV Import"),
            (self.settings_widget, "Beállítások")
        ]

        for widget, title in widgets:
            self.tabs.addTab(widget, title)

        layout.addWidget(self.tabs)
        self.setCentralWidget(root)

        self.taxpayer_selector.currentIndexChanged.connect(
            self.taxpayer_changed
        )

        self.tabs.currentChanged.connect(
            self.refresh_current_tab
        )

        self.load_taxpayers()

    def load_taxpayers(self):

        previous_id = self.taxpayer_selector.currentData()

        conn = get_connection()

        try:
            rows = conn.execute(
                """
                SELECT id, name
                FROM taxpayers
                WHERE active = 1
                ORDER BY name
                """
            ).fetchall()
        finally:
            conn.close()

        self.taxpayer_selector.blockSignals(True)
        self.taxpayer_selector.clear()

        for row in rows:
            self.taxpayer_selector.addItem(
                row["name"],
                row["id"]
            )

        index = self.taxpayer_selector.findData(previous_id)

        if index >= 0:
            self.taxpayer_selector.setCurrentIndex(index)

        self.taxpayer_selector.blockSignals(False)

        self.taxpayer_changed()

    def taxpayer_changed(self):

        taxpayer_id = self.taxpayer_selector.currentData()

        set_current_taxpayer_id(taxpayer_id)

        self.refresh_current_tab()

    def refresh_current_tab(self, index=None):

        widget = self.tabs.currentWidget()

        if widget is None:
            return

        for method_name in (
            "refresh_data",
            "load_partners",
            "load_connection",
            "load_profiles",
            "load_taxpayers"
        ):
            method = getattr(widget, method_name, None)

            if callable(method):
                method()
                break

        if widget is self.import_widget:
            self.import_widget.load_logs()

    @staticmethod
    def get_current_taxpayer_id():

        from app_context import get_current_taxpayer_id

        return get_current_taxpayer_id()
