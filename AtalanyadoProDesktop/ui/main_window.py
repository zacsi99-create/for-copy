from PySide6.QtWidgets import (
    QMainWindow,
    QTabWidget
)

from ui.dashboard_widget import DashboardWidget
from ui.taxpayers_widget import TaxpayersWidget
from ui.revenues_widget import RevenuesWidget
from ui.settings_widget import SettingsWidget
from ui.calculator_widget import CalculatorWidget
from ui.invoices_widget import InvoicesWidget
from ui.payments_widget import PaymentsWidget
from ui.taxpayer_profile_widget import TaxpayerProfileWidget
from ui.partners_widget import PartnersWidget
from ui.import_widget import ImportWidget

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
            RevenuesWidget(),
            "Bevételek"
        )

        tabs.addTab(
            CalculatorWidget(),
            "Számítás"
        )

        tabs.addTab(
            SettingsWidget(),
            "Beállítások"
        )

        tabs.addTab(
    PaymentsWidget(),
    "Kifizetések"
    )
        
        self.setCentralWidget(
            tabs
        )
        tabs.addTab(
    InvoicesWidget(),
    "Számlák"
    )
    tabs.addTab(
    PartnersWidget(),
    "Partnerek"
    )
    tabs.addTab(
    ImportWidget(),
    "NAV Import"
    )
