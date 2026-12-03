from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QComboBox,
    QPushButton,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QCheckBox,
    QDoubleSpinBox
)

from database import get_connection


class TaxpayerProfileWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.current_profile_id = None

        self.taxpayer_combo = QComboBox()

        self.year_combo = QComboBox()

        for year in range(2025, 2036):
            self.year_combo.addItem(str(year))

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

        self.disabled_benefit_check = QCheckBox(
            "Személyi kedvezmény"
        )

        self.young_under_25_check = QCheckBox(
            "25 év alatti"
        )

        self.mother_under_30_check = QCheckBox(
            "30 év alatti anya"
        )

        self.personal_allowance_check = QCheckBox(
            "Családi kedvezmény"
        )

        self.monthly_tax_relief_spin = QDoubleSpinBox()
        self.monthly_tax_relief_spin.setRange(
            0,
            999999999
        )
        self.monthly_tax_relief_spin.setDecimals(0)

        self.new_button = QPushButton("Új")
        self.save_button = QPushButton("Mentés")
        self.delete_button = QPushButton("Törlés")

        self.table = QTableWidget()

        self.table.setColumnCount(7)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Vállalkozó",
            "Év",
            "Adózás",
            "Költség %",
            "ÁFA",
            "Nyugdíjas"
        ])

        form = QFormLayout()

        form.addRow(
            "Vállalkozó",
            self.taxpayer_combo
        )

        form.addRow(
            "Adóév",
            self.year_combo
        )

        form.addRow(
            "Adózási mód",
            self.tax_mode_combo
        )

        form.addRow(
            "Költséghányad %",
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
