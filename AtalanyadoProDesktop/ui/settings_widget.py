from datetime import datetime

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QScrollArea,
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
        self.year_spin.setRange(2025, 2100)
        self.year_spin.setValue(datetime.now().year)

        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(8, 32)
        self.font_size_spin.setValue(12)

        self.fields = {}

        self.create_fields()
        self.create_layout()
        self.connect_signals()

        self.load_font_size()
        self.load_settings()

    def create_number_field(
        self,
        name,
        maximum=999999999999,
        decimals=0,
        suffix=""
    ):

        spin = QDoubleSpinBox()

        spin.setRange(0, maximum)
        spin.setDecimals(decimals)
        spin.setGroupSeparatorShown(True)
        spin.setSingleStep(1 if decimals else 1000)

        if suffix:
            spin.setSuffix(suffix)

        self.fields[name] = spin

        return spin

    def create_fields(self):

        self.create_number_field(
            "minimum_wage"
        )

        self.create_number_field(
            "guaranteed_wage"
        )

        self.create_number_field(
            "annual_exempt_limit"
        )

        self.create_number_field(
            "tb_rate",
            maximum=100,
            decimals=4,
            suffix=" %"
        )

        self.create_number_field(
            "social_rate",
            maximum=100,
            decimals=4,
            suffix=" %"
        )

        self.create_number_field(
            "income_tax_rate",
            maximum=100,
            decimals=4,
            suffix=" %"
        )

        self.create_number_field(
            "tax_credit_rate",
            maximum=100,
            decimals=4,
            suffix=" %"
        )

        self.create_number_field(
            "tb_minimum_base_multiplier",
            maximum=10,
            decimals=4
        )

        self.create_number_field(
            "social_minimum_base_multiplier",
            maximum=10,
            decimals=4
        )

        self.create_number_field(
            "family_allowance_1_child"
        )

        self.create_number_field(
            "family_allowance_2_children"
        )

        self.create_number_field(
            "family_allowance_3_children"
        )

        self.create_number_field(
            "young_under_25_monthly_amount"
        )

        self.create_number_field(
            "mother_under_30_monthly_amount"
        )

        self.create_number_field(
            "personal_allowance_monthly_amount"
        )

    def create_layout(self):

        main_layout = QVBoxLayout(self)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        content = QWidget()
        content_layout = QVBoxLayout(content)

        general_group = QGroupBox(
            "Általános beállítások"
        )

        general_form = QFormLayout()

        general_form.addRow(
            "Betűméret (pt)",
            self.font_size_spin
        )

        general_group.setLayout(general_form)

        content_layout.addWidget(general_group)

        year_group = QGroupBox(
            "Adóév"
        )

        year_form = QFormLayout()

        year_form.addRow(
            "Adóév",
            self.year_spin
        )

        year_group.setLayout(year_form)

        content_layout.addWidget(year_group)

        wage_group = QGroupBox(
            "Bér- és adómentességi paraméterek"
        )

        wage_form = QFormLayout()

        wage_form.addRow(
            "Minimálbér (Ft/hó)",
            self.fields["minimum_wage"]
        )

        wage_form.addRow(
            "Garantált bérminimum (Ft/hó)",
            self.fields["guaranteed_wage"]
        )

        wage_form.addRow(
            "Éves adómentes jövedelem (Ft)",
            self.fields["annual_exempt_limit"]
        )

        wage_group.setLayout(wage_form)

        content_layout.addWidget(wage_group)

        rates_group = QGroupBox(
            "Adó- és járulékkulcsok"
        )

        rates_form = QFormLayout()

        rates_form.addRow(
            "TB járulék",
            self.fields["tb_rate"]
        )

        rates_form.addRow(
            "Szocho",
            self.fields["social_rate"]
        )

        rates_form.addRow(
            "SZJA",
            self.fields["income_tax_rate"]
        )

        rates_form.addRow(
            "Adójóváírás",
            self.fields["tax_credit_rate"]
        )

        rates_group.setLayout(rates_form)

        content_layout.addWidget(rates_group)

        minimum_group = QGroupBox(
            "Minimum járulékalapok"
        )

        minimum_form = QFormLayout()

        minimum_form.addRow(
            "TB minimumalap szorzó",
            self.fields[
                "tb_minimum_base_multiplier"
            ]
        )

        minimum_form.addRow(
            "Szocho minimumalap szorzó",
            self.fields[
                "social_minimum_base_multiplier"
            ]
        )

        minimum_group.setLayout(minimum_form)

        content_layout.addWidget(minimum_group)

        family_group = QGroupBox(
            "Családi kedvezmény"
        )

        family_form = QFormLayout()

        family_form.addRow(
            "1 gyermek (Ft/hó)",
            self.fields[
                "family_allowance_1_child"
            ]
        )

        family_form.addRow(
            "2 gyermek (Ft/hó)",
            self.fields[
                "family_allowance_2_children"
            ]
        )

        family_form.addRow(
            "3 vagy több gyermek (Ft/hó)",
            self.fields[
                "family_allowance_3_children"
            ]
        )

        family_group.setLayout(family_form)

        content_layout.addWidget(family_group)

        relief_group = QGroupBox(
            "Egyéb SZJA-kedvezmények"
        )

        relief_form = QFormLayout()

        relief_form.addRow(
            "25 év alatti kedvezmény (Ft/hó)",
            self.fields[
                "young_under_25_monthly_amount"
            ]
        )

        relief_form.addRow(
            "30 év alatti anya (Ft/hó)",
            self.fields[
                "mother_under_30_monthly_amount"
            ]
        )

        relief_form.addRow(
            "Személyi kedvezmény (Ft/hó)",
            self.fields[
                "personal_allowance_monthly_amount"
            ]
        )

        relief_group.setLayout(relief_form)

        content_layout.addWidget(relief_group)

        self.status_label = QLabel(
            "Válassz adóévet."
        )

        content_layout.addWidget(
            self.status_label
        )

        buttons = QHBoxLayout()

        self.load_button = QPushButton(
            "Betöltés"
        )

        self.save_button = QPushButton(
            "Mentés"
        )

        self.default_button = QPushButton(
            "Mezők ürítése"
        )

        buttons.addWidget(
            self.load_button
        )

        buttons.addWidget(
            self.default_button
        )

        buttons.addWidget(
            self.save_button
        )

        content_layout.addLayout(buttons)

        content_layout.addStretch()

        scroll.setWidget(content)

        main_layout.addWidget(scroll)

    def connect_signals(self):

        self.load_button.clicked.connect(
            self.load_settings
        )

        self.save_button.clicked.connect(
            self.save_settings
        )

        self.default_button.clicked.connect(
            self.clear_fields
        )

        self.year_spin.valueChanged.connect(
            self.load_settings
        )

        self.font_size_spin.valueChanged.connect(
            self.apply_font_size
        )

    def clear_fields(self):

        for spin in self.fields.values():
            spin.setValue(0)

        self.status_label.setText(
            "A mezők kiürítve. Mentés még nem történt."
        )

    def load_font_size(self):

        conn = get_connection()

        try:

            row = conn.execute(
                """
                SELECT ui_font_size
                FROM app_settings
                ORDER BY id DESC
                LIMIT 1
                """
            ).fetchone()

        except Exception:

            row = None

        finally:

            conn.close()

        if row:

            self.font_size_spin.setValue(
                row["ui_font_size"]
            )

        self.apply_font_size()

    def apply_font_size(self):

        app = QApplication.instance()

        if app is None:
            return

        font = app.font()

        font.setPointSize(
            self.font_size_spin.value()
        )

        app.setFont(font)

        for widget in app.allWidgets():

            widget_font = widget.font()

            widget_font.setPointSize(
                self.font_size_spin.value()
            )

            widget.setFont(widget_font)

    def save_font_size(self):

        conn = get_connection()

        try:

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS app_settings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ui_font_size INTEGER DEFAULT 12
                )
                """
            )

            conn.execute(
                """
                DELETE FROM app_settings
                """
            )

            conn.execute(
                """
                INSERT INTO app_settings (
                    ui_font_size
                )
                VALUES (?)
                """,
                (
                    self.font_size_spin.value(),
                )
            )

            conn.commit()

        finally:

            conn.close()

        self.apply_font_size()

    def load_settings(self):

        year = self.year_spin.value()

        conn = get_connection()

        try:

            row = conn.execute(
                """
                SELECT *
                FROM tax_settings
                WHERE tax_year = ?
                """,
                (year,)
            ).fetchone()

        finally:

            conn.close()

        self.clear_fields()

        if row is None:

            self.status_label.setText(
                f"{year}: nincs mentett adóparaméter."
            )

            return

        available_columns = row.keys()

        for name, spin in self.fields.items():

            if name in available_columns:

                value = row[name]

                spin.setValue(
                    value if value is not None else 0
                )

        self.status_label.setText(
            f"{year}: adóparaméterek betöltve."
        )

    def save_settings(self):

        year = self.year_spin.value()

        field_names = list(
            self.fields.keys()
        )

        values = [
            self.fields[name].value()
            for name in field_names
        ]

        conn = get_connection()

        try:

            existing_columns = {
                row["name"]
                for row in conn.execute(
                    "PRAGMA table_info(tax_settings)"
                ).fetchall()
            }

            missing_columns = [
                name
                for name in field_names
                if name not in existing_columns
            ]

            if missing_columns:

                raise ValueError(
                    "Hiányzó adatbázismezők: "
                    + ", ".join(missing_columns)
                    + ". A database.py sémáját "
                    "frissíteni kell."
                )

            columns = ", ".join(
                ["tax_year"] + field_names
            )

            placeholders = ", ".join(
                ["?"] * (len(field_names) + 1)
            )

            updates = ", ".join(
                f"{name}=excluded.{name}"
                for name in field_names
            )

            sql = f"""
                INSERT INTO tax_settings (
                    {columns}
                )
                VALUES (
                    {placeholders}
                )
                ON CONFLICT(tax_year)
                DO UPDATE SET
                    {updates}
            """

            conn.execute(
                sql,
                [year] + values
            )

            conn.commit()

        except Exception as ex:

            conn.rollback()

            QMessageBox.critical(
                self,
                "Mentési hiba",
                str(ex)
            )

            return

        finally:

            conn.close()

        try:

            self.save_font_size()

        except Exception as ex:

            QMessageBox.warning(
                self,
                "Betűméret mentési hiba",
                str(ex)
            )

        self.status_label.setText(
            f"{year}: adóparaméterek mentve."
        )

        QMessageBox.information(
            self,
            "Mentés",
            f"A {year}. évi adóparaméterek mentve."
        )
