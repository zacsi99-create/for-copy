from PySide6.QtWidgets import (
    QMainWindow,
    QTabWidget
)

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

        self.setWindowTitle(
            "Átalányadó Pro"
        )

        self.resize(
            1400,
            900
        )

        tabs = QTabWidget()

        tabs.addTab(
            DashboardWidget(),
            "Dashboard"
        )

        tabs.addTab(
            TaxpayersWidget(),
            "Adózók"
        )

        tabs.addTab(
            TaxpayerProfileWidget(),
            "Adózási profil"
        )

        tabs.addTab(
            PartnersWidget(),
            "Partnerek"
        )

        tabs.addTab(
            InvoicesWidget(),
            "Számlák"
        )

        tabs.addTab(
            PaymentsWidget(),
            "Kifizetések"
        )

        tabs.addTab(
            CalculatorWidget(),
            "Számítás"
        )

        tabs.addTab(
            ImportWidget(),
            "NAV Import"
        )

        tabs.addTab(
            SettingsWidget(),
            "Beállítások"
        )

        self.setCentralWidget(
            tabs
        )
