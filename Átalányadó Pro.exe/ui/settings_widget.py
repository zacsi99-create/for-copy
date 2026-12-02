from PySide6.QtWidgets import (
    QWidget,
    QFormLayout,
    QLineEdit,
    QPushButton
)


class SettingsWidget(QWidget):

    def __init__(self):

        super().__init__()

        layout = QFormLayout()

        self.setLayout(
            layout
        )

        self.tax_year = QLineEdit()

        self.tb_rate = QLineEdit()

        self.szocho_rate = QLineEdit()

        self.szja_rate = QLineEdit()

        self.tax_free = QLineEdit()

        layout.addRow(
            "Év",
            self.tax_year
        )

        layout.addRow(
            "TB %",
            self.tb_rate
        )

        layout.addRow(
            "Szocho %",
            self.szocho_rate
        )

        layout.addRow(
            "SZJA %",
            self.szja_rate
        )

        layout.addRow(
            "Adómentes keret",
            self.tax_free
        )

        save_btn = QPushButton(
            "Mentés"
        )

        layout.addRow(
            save_btn
        )
