from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QLineEdit,
    QPushButton,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QComboBox,
    QCheckBox,
    QTextEdit
)

from database import get_connection


class TaxpayersWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.current_taxpayer_id = None

        self.name_edit = QLineEdit()
        self.tax_number_edit = QLineEdit()

        self.activity_name_edit = QLineEdit()
        self.activity_code_edit = QLineEdit()

        self.tax_mode_combo = QComboBox()
        self.tax_mode_combo.addItems([
            "Átalányadózó",
            "Vállalkozói SZJA"
        ])

        self.expense_ratio_combo = QComboBox()
        self.expense_ratio_combo.addItems([
            "40",
            "80",
            "90"
        ])

        self.vat_mode_combo = QComboBox()
        self.vat_mode_combo.addItems([
            "Alanyi mentes",
            "ÁFA körös"
        ])

        self.pensioner_check = QCheckBox(
            "Nyugdíjas"
        )

        self.insured_elsewhere_check = QCheckBox(
            "36 órás munkaviszony"
        )

        self.suspended_check = QCheckBox(
            "Szüneteltetett"
        )

        self.notes_edit = QTextEdit()

        self.new_button = QPushButton("Új")
        self.save_button = QPushButton("Mentés")
        self.delete_button = QPushButton("Törlés")

        self.table = QTableWidget()

        self.table.setColumnCount(6)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Név",
            "Adószám",
            "Költség %",
            "ÁFA",
            "Nyugdíjas"
        ])

        form = QFormLayout()

        form.addRow(
            "Név",
            self.name_edit
        )

        form.addRow(
            "Adószám",
            self.tax_number_edit
        )

        form.addRow(
            "Tevékenység",
            self.activity_name_edit
        )

        form.addRow(
            "ÖVTJ",
            self.activity_code_edit
        )

        form.addRow(
            "Adózási mód",
            self.tax_mode_combo
        )

        form.addRow(
            "Költséghányad",
            self.expense_ratio_combo
        )

        form.addRow(
            "ÁFA mód",
            self.vat_mode_combo
        )

        form.addRow(
            self.pensioner_check
        )

        form.addRow(
            self.insured_elsewhere_check
        )

        form.addRow(
            self.suspended_check
        )

        form.addRow(
            "Megjegyzés",
            self.notes_edit
        )

        buttons = QHBoxLayout()

        buttons.addWidget(
            self.new_button
        )

        buttons.addWidget(
            self.save_button
        )

        buttons.addWidget(
            self.delete_button
        )

        layout = QVBoxLayout()

        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(self.table)

        self.setLayout(layout)

        self.new_button.clicked.connect(
            self.new_taxpayer
        )

        self.save_button.clicked.connect(
            self.save_taxpayer
        )

        self.delete_button
