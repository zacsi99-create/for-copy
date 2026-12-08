from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QDoubleSpinBox,
    QMessageBox,
    QApplication
)

from database import get_connection


class SettingsWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.year_spin = QSpinBox()
        self.year_spin.setRange(2025, 2035)

        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(8, 32)
        self.font_size_spin.setValue(12)

        self.minimum_wage_spin = (
            QDoubleSpinBox()
        )

        self.minimum_wage_spin.setRange(
            0,
            999999999
        )

        self.minimum_wage_spin.setDecimals(0)

        self.guaranteed_wage_spin = (
            QDoubleSpinBox()
        )

        self.guaranteed_wage_spin.setRange(
            0,
            999999999
        )

        self.guaranteed_wage_spin.setDecimals(0)

        self.exempt_limit_spin = (
            QDoubleSpinBox()
        )

        self.exempt_limit_spin.setRange(
            0,
            999999999
        )

        self.exempt_limit_spin.setDecimals(0)

        self.tb_rate_spin = (
            QDoubleSpinBox()
        )

        self.tb_rate_spin.setRange(
            0,
            100
        )

        self.social_rate_spin = (
            QDoubleSpinBox()
        )

        self.social_rate_spin.setRange(
            0,
            100
        )

        self.income_tax_rate_spin = (
            QDoubleSpinBox()
        )

        self.income_tax_rate_spin.setRange(
            0,
            100
        )

        self.tax_credit_rate_spin = (
            QDoubleSpinBox()
        )

        self.tax_credit_rate_spin.setRange(
            0,
            100
        )

        self.load_button = QPushButton(
            "Betöltés"
        )

        self.save_button = QPushButton(
            "Mentés"
        )

        form = QFormLayout()

        form.addRow(
            "Adóév",
            self.year_spin
        )

        form.addRow(
            "Betűméret (pt)",
            self.font_size_spin
        )

        form.addRow(
            "Minimálbér",
            self.minimum_wage_spin
        )

        form.addRow(
            "Garantált bérminimum",
            self.guaranteed_wage_spin
        )

        form.addRow(
            "Adómentes keret",
            self.exempt_limit_spin
        )

        form.addRow(
            "TB járulék %",
            self.tb_rate_spin
        )

        form.addRow(
            "Szocho %",
            self.social_rate_spin
        )

        form.addRow(
            "SZJA %",
            self.income_tax_rate_spin
        )

        form.addRow(
            "Adó
