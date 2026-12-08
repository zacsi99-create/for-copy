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

from ui.dashboard_widget import DashboardWidget
from ui.taxpayers_widget import TaxpayersWidget
from ui.taxpayer_profile_widget import (
    TaxpayerProfileWidget
)
from ui.partners_widget import PartnersWidget
from ui.invoices_widget import InvoicesWidget
from ui.payments_widget import PaymentsWidget
from ui.calculator_widget import CalculatorWidget
from ui.import_widget import ImportWidget
from ui.settings_widget import SettingsWidget


class MainWindow(QMainWindow):

    current_taxpayer_id = None

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "Átalányadó Pro"
        )

        self.resize(
            1600,
            1000
        )

        root = QWidget()

        self.taxpayer_selector = QComboBox()

        self.active_label = QLabel(
            "Aktív vállalkozó:"
        )

        top_layout = QHBoxLayout()

        top_layout.addWidget(
            self.active_label
        )

        top_layout.addWidget(
            self.taxpayer_selector
        )

        self.tabs = QTabWidget()

        self.dashboard_widget = (
            DashboardWidget()
        )

        self.taxpayer_widget = (
            TaxpayersWidget()
        )

        self.taxpayer_profile_widget = (
            TaxpayerProfileWidget()
        )

        self.partners_widget = (
            PartnersWidget()
        )

        self.invoices_widget = (
            InvoicesWidget()
        )

        self.payments_widget = (
            PaymentsWidget()
        )

        self.calculator_widget = (
            CalculatorWidget()
        )

        self.import_widget = (
            ImportWidget()
        )

        self.settings_widget = (
            SettingsWidget()
        )

        self.tabs.addTab(
            self.dashboard_widget,
            "Dashboard"
        )

        self.tabs.addTab(
            self.taxpayer_widget,
            "Adózók"
        )

        self.tabs.addTab(
            self.taxpayer_profile_widget,
            "Adózási profil"
        )

        self.tabs.addTab(
            self.partners_widget,
            "Partnerek"
        )

        self.tabs.addTab(
            self.invoices_widget,
            "Számlák"
        )

        self.tabs.addTab(
            self.payments_widget,
            "Kifizetések"
        )

        self.tabs.addTab(
            self.calculator_widget,
            "Számítás"
        )

        self.tabs.addTab(
            self.import_widget,
            "NAV Import"
        )

        self.tabs.addTab(
            self.settings_widget,
            "Beállítások"
        )

        layout = QVBoxLayout()

        layout.addLayout(top_layout)

        layout.addWidget(
            self.tabs
        )

        root.setLayout(layout)

        self.setCentralWidget(
            root
        )

        self.taxpayer_selector.currentIndexChanged.connect(
            self.taxpayer_changed
        )

        self.load_taxpayers()

    def load_taxpayers(self):

        self.taxpayer_selector.clear()

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                id,
                name
            FROM taxpayers
            WHERE active = 1
            ORDER BY name
            """
        ).fetchall()

        conn.close()

        for row in rows:

            self.taxpayer_selector.addItem(
                row["name"],
                row["id"]
            )

        if rows:

            MainWindow.current_taxpayer_id = (
                rows[0]["id"]
            )

    def taxpayer_changed(self):

        taxpayer_id = (
            self.taxpayer_selector.currentData()
        )

        MainWindow.current_taxpayer_id = (
            taxpayer_id
        )

    @staticmethod
    def get_current_taxpayer_id():

        return (
            MainWindow.current_taxpayer_id
        )
