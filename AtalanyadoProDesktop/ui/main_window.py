from PySide6.QtWidgets import (
    QMainWindow,
    QTabWidget
)

from ui.dashboard_widget import DashboardWidget
from ui.taxpayers_widget import TaxpayersWidget
from ui.settings_widget import SettingsWidget


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Átalányadó Pro")
        self.resize(1200, 800)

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
            SettingsWidget(),
            "Beállítások"
        )

        self.setCentralWidget(tabs)
