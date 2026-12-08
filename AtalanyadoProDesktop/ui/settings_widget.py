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
            "Adójóváírás %",
            self.tax_credit_rate_spin
        )

        buttons = QHBoxLayout()

        buttons.addWidget(
            self.load_button
        )

        buttons.addWidget(
            self.save_button
        )

        layout = QVBoxLayout()

        layout.addWidget(
            QLabel("Rendszerbeállítások")
        )

        layout.addLayout(form)

        layout.addLayout(buttons)

        self.setLayout(layout)

        self.load_button.clicked.connect(
            self.load_settings
        )

        self.save_button.clicked.connect(
            self.save_settings
        )

        self.year_spin.valueChanged.connect(
            self.load_settings
        )

        self.load_defaults()
        self.load_font_size()
        self.load_settings()

    def load_defaults(self):

        self.minimum_wage_spin.setValue(
            290800
        )

        self.guaranteed_wage_spin.setValue(
            348800
        )

        self.exempt_limit_spin.setValue(
            1200000
        )

        self.tb_rate_spin.setValue(
            18.5
        )

        self.social_rate_spin.setValue(
            13
        )

        self.income_tax_rate_spin.setValue(
            15
        )

        self.tax_credit_rate_spin.setValue(
            0
        )

    def load_font_size(self):

        conn = get_connection()

        row = conn.execute(
            """
            SELECT ui_font_size
            FROM app_settings
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()

        conn.close()

        if row:

            self.font_size_spin.setValue(
                row["ui_font_size"]
            )

            QApplication.instance().setStyleSheet(
                f"""
                * {{
                    font-size:
                    {row["ui_font_size"]}pt;
                }}
                """
            )

    def load_settings(self):

        year = self.year_spin.value()

        conn = get_connection()

        row = conn.execute(
            """
            SELECT *
            FROM tax_settings
            WHERE tax_year = ?
            """,
            (
                year,
            )
        ).fetchone()

        conn.close()

        if row is None:

            self.load_defaults()
            return

        self.minimum_wage_spin.setValue(
            row["minimum_wage"] or 0
        )

        self.guaranteed_wage_spin.setValue(
            row["guaranteed_wage"] or 0
        )

        self.exempt_limit_spin.setValue(
            row["exempt_limit"] or 0
        )

        self.tb_rate_spin.setValue(
            row["tb_rate"] or 0
        )

        self.social_rate_spin.setValue(
            row["social_rate"] or 0
        )

        self.income_tax_rate_spin.setValue(
            row["income_tax_rate"] or 0
        )

        self.tax_credit_rate_spin.setValue(
            row["tax_credit_rate"] or 0
        )

    def save_font_size(self):

        conn = get_connection()

        conn.execute(
            """
            DELETE FROM app_settings
            """
        )

        conn.execute(
            """
            INSERT INTO app_settings
            (
                ui_font_size
            )
            VALUES
            (
                ?
            )
            """,
            (
                self.font_size_spin.value(),
            )
        )

        conn.commit()
        conn.close()

        QApplication.instance().setStyleSheet(
            f"""
            * {{
                font-size:
                {self.font_size_spin.value()}pt;
            }}
            """
        )

    def save_settings(self):

        year = self.year_spin.value()

        conn = get_connection()

        existing = conn.execute(
            """
            SELECT id
            FROM tax_settings
            WHERE tax_year = ?
            """,
            (
                year,
            )
        ).fetchone()

        values = (

            self.minimum_wage_spin.value(),

            self.guaranteed_wage_spin.value(),

            self.exempt_limit_spin.value(),

            self.tb_rate_spin.value(),

            self.social_rate_spin.value(),

            self.income_tax_rate_spin.value(),

            self.tax_credit_rate_spin.value()
        )

        if existing:

            conn.execute(
                """
                UPDATE tax_settings
                SET
                    minimum_wage=?,
                    guaranteed_wage=?,
                    exempt_limit=?,
                    tb_rate=?,
                    social_rate=?,
                    income_tax_rate=?,
                    tax_credit_rate=?
                WHERE tax_year=?
                """,
                values + (
                    year,
                )
            )

        else:

            conn.execute(
                """
                INSERT INTO tax_settings
                (
                    tax_year,
                    minimum_wage,
                    guaranteed_wage,
                    exempt_limit,
                    tb_rate,
                    social_rate,
                    income_tax_rate,
                    tax_credit_rate
                )
                VALUES
                (
                    ?,?,?,?,?,?,?,?
                )
                """,
                (
                    year,
                ) + values
            )

        conn.commit()
        conn.close()

        self.save_font_size()

        QMessageBox.information(
            self,
            "Mentés",
            "Beállítások mentve."
        )
