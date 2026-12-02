from PySide6.QtWidgets import QMainWindow
from PySide6.QtWidgets import QWidget
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QListWidget
from PySide6.QtWidgets import QStackedWidget

from ui.dashboard_widget import DashboardWidget
from ui.taxpayers_widget import TaxpayersWidget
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

        root = QWidget()

        self.setCentralWidget(
            root
        )

        layout = QHBoxLayout()

        root.setLayout(layout)

        self.menu = QListWidget()

        self.menu.addItem(
            "Dashboard"
        )

        self.menu.addItem(
            "Adózók"
        )

        self.menu.addItem(
            "Adóparaméterek"
        )

        layout.addWidget(
            self.menu,
            1
        )

        self.pages = QStackedWidget()

        layout.addWidget(
            self.pages,
            5
        )

        self.pages.addWidget(
            DashboardWidget()
        )

        self.pages.addWidget(
            TaxpayersWidget()
        )

        self.pages.addWidget(
            SettingsWidget()
        )

        self.menu.currentRowChanged.connect(
            self.pages.setCurrentIndex
        )
