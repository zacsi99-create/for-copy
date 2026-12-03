from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel
)


class RevenuesWidget(QWidget):

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout()

        layout.addWidget(
            QLabel("Bevételek")
        )

        self.setLayout(layout)
