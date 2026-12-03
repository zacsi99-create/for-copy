from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QDoubleSpinBox,
    QMessageBox
)

from database import get_connection


class SettingsWidget(QWidget):

    def __init__(self):
        super().__init__()

        self.year_spin = QSpinBox()
        self.year_spin.setRange(2025, 2035)

        self.exempt_limit = QDoubleSpinBox()
        self.exempt_limit.setRange(0, 999999999)
        self.exempt_limit.setDecimals(0)

        self.pension_rate = QDoubleSpinBox()
        self.pension_rate.setRange(0, 100)
        self.pension_rate.setDecimals(2)

        self.health_rate = QDoubleSpinBox()
        self.health_rate.setRange(0, 100)
        self.health_rate.setDecimals(2)

        self.social_rate = QDoubleSpinBox()
        self.social_rate.setRange(0, 100)
        self.social_rate.setDecimals(2)

        self.income_rate = QDoubleSpinBox()
        self.income_rate.setRange(0, 100)
        self.income_rate.setDecimals(2)

        self.load_button = QPushButton("Betöltés")
        self.save_button = QPushButton("Mentés")

        form = QFormLayout()

        form.addRow(
            "Adóév",
            self.year_spin
        )

        form.addRow(
            "Adómentes keret",
            self.exempt_limit
        )

        form.addRow(
            "Nyugdíjjárulék %",
            self.pension_rate
        )

        form.addRow(
            "Egészségbiztosítás %",
            self.health_rate
        )

        form.addRow(
            "Szocho %",
            self.social_rate
        )

        form.addRow(
            "SZJA %",
            self.income_rate
        )

        buttons = QHBoxLayout()

        buttons.addWidget(self.load_button)
        buttons.addWidget(self.save_button)

        layout = QVBoxLayout()

        title = QLabel("Adóparaméterek")

        layout.addWidget(title)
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

        self.load_default_values()

        self.load_settings()

    def load_default_values(self):

        self.exempt_limit.setValue(1200000)

        self.pension_rate.setValue(10)

        self.health_rate.setValue(7)

        self.social_rate.setValue(13)

        self.income_rate.setValue(15)

    def load_settings(self):

        year = self.year_spin.value()

        conn = get_connection()

        row = conn.execute(
            """
            SELECT *
            FROM tax_settings
            WHERE tax_year = ?
            """,
            (year,)
        ).fetchone()

        conn.close()

        if row is None:

            self.load_default_values()

            return

        self.exempt_limit.setValue(
            row["exempt_limit"] or 0
        )

        self.pension_rate.setValue(
            row["pension_rate"] or 0
        )

        self.health_rate.setValue(
            row["health_rate"] or 0
        )

        self.social_rate.setValue(
            row["social_rate"] or 0
        )

        self.income_rate.setValue(
            row["income_rate"] or 0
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
            (year,)
        ).fetchone()

        if existing:

            conn.execute(
                """
                UPDATE tax_settings
                SET
                    exempt_limit = ?,
                    pension_rate = ?,
                    health_rate = ?,
                    social_rate = ?,
                    income_rate = ?
                WHERE tax_year = ?
                """,
                (
                    self.exempt_limit.value(),
                    self.pension_rate.value(),
                    self.health_rate.value(),
                    self.social_rate.value(),
                    self.income_rate.value(),
                    year
                )
            )

        else:

            conn.execute(
                """
                INSERT INTO tax_settings
                (
                    tax_year,
                    exempt_limit,
                    pension_rate,
                    health_rate,
                    social_rate,
                    income_rate
                )
                VALUES
                (
                    ?,
                    ?,
                    ?,
                    ?,
                    ?,
                    ?
                )
                """,
                (
                    year,
                    self.exempt_limit.value(),
                    self.pension_rate.value(),
                    self.health_rate.value(),
                    self.social_rate.value(),
                    self.income_rate.value()
                )
            )

        conn.commit()
        conn.close()

        QMessageBox.information(
            self,
            "Mentés",
            f"A {year}. évi adóparaméterek mentve."
        )
