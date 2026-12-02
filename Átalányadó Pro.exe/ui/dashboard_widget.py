from PySide6.QtWidgets import QWidget
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QVBoxLayout


class DashboardWidget(QWidget):

    def __init__(self):

        super().__init__()

        layout = QVBoxLayout()

        self.setLayout(layout)

        title = QLabel(
            "Dashboard"
        )

        layout.addWidget(title)

        self.revenue = QLabel(
            "Bevétel: 0 Ft"
        )

        layout.addWidget(
            self.revenue
        )

        self.tb = QLabel(
            "TB: 0 Ft"
        )

        layout.addWidget(
            self.tb
        )

        self.szocho = QLabel(
            "Szocho: 0 Ft"
        )

        layout.addWidget(
            self.szocho
        )
