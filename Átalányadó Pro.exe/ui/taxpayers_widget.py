from PySide6.QtWidgets import QWidget
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QTableWidget


class TaxpayersWidget(QWidget):

    def __init__(self):

        super().__init__()

        layout = QVBoxLayout()

        self.setLayout(layout)

        add_btn = QPushButton(
            "Új adózó"
        )

        layout.addWidget(
            add_btn
        )

        self.table = QTableWidget()

        self.table.setColumnCount(4)

        self.table.setHorizontalHeaderLabels(
            [
                "Név",
                "Adószám",
                "TAJ",
                "Költséghányad"
            ]
        )

        layout.addWidget(
            self.table
        )
