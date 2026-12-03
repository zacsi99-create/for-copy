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

        form.addRow(
            self.disabled_benefit_check
        )

        form.addRow(
            self.young_under_25_check
        )

        form.addRow(
            self.mother_under_30_check
        )

        form.addRow(
            self.personal_allowance_check
        )

        form.addRow(
            "Havi adókedvezmény",
            self.monthly_tax_relief_spin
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
            self.new_profile
        )

        self.save_button.clicked.connect(
            self.save_profile
        )

        self.delete_button.clicked.connect(
            self.delete_profile
        )

        self.table.cellClicked.connect(
            self.load_selected_profile
        )

        self.load_taxpayers()
        self.load_profiles()

    def load_taxpayers(self):

        self.taxpayer_combo.clear()

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                id,
                name
            FROM taxpayers
            ORDER BY name
            """
        ).fetchall()

        conn.close()

        for row in rows:

            self.taxpayer_combo.addItem(
                row["name"],
                row["id"]
            )

    def new_profile(self):

        self.current_profile_id = None

        self.year_combo.setCurrentText(
            "2026"
        )

        self.tax_mode_combo.setCurrentText(
            "Átalányadózó"
        )

        self.expense_ratio_combo.setCurrentText(
            "40"
        )

        self.vat_mode_combo.setCurrentText(
            "Alanyi mentes"
        )

        self.pensioner_check.setChecked(False)
        self.insured_elsewhere_check.setChecked(False)

        self.disabled_benefit_check.setChecked(False)
        self.young_under_25_check.setChecked(False)
        self.mother_under_30_check.setChecked(False)
        self.personal_allowance_check.setChecked(False)

        self.monthly_tax_relief_spin.setValue(0)

    def save_profile(self):

        if self.taxpayer_combo.count() == 0:

            QMessageBox.warning(
                self,
                "Hiba",
                "Nincs vállalkozó."
            )

            return

        taxpayer_id = self.taxpayer_combo.currentData()

        tax_year = int(
            self.year_combo.currentText()
        )

        conn = get_connection()

        existing = conn.execute(
            """
            SELECT id
            FROM taxpayer_profiles
            WHERE taxpayer_id = ?
            AND tax_year = ?
            """,
            (
                taxpayer_id,
                tax_year
            )
        ).fetchone()

        if self.current_profile_id is None and existing:

            QMessageBox.warning(
                self,
                "Hiba",
                "Erre az évre már létezik profil."
            )

            conn.close()
            return

        if self.current_profile_id is None:

            conn.execute(
                """
                INSERT INTO taxpayer_profiles
                (
                    taxpayer_id,
                    tax_year,
                    tax_mode,
                    expense_ratio,
                    vat_mode,
                    pensioner,
                    insured_elsewhere,
                    disabled_benefit,
                    young_under_25,
                    mother_under_30,
                    personal_allowance,
                    monthly_tax_relief,
                    active
                )
                VALUES
                (
                    ?,?,?,?,?,?,?,?,?,?,?,?,1
                )
                """,
                (
                    taxpayer_id,
                    tax_year,
                    self.tax_mode_combo.currentText(),
                    int(
                        self.expense_ratio_combo.currentText()
                    ),
                    self.vat_mode_combo.currentText(),
                    1 if self.pensioner_check.isChecked() else 0,
                    1 if self.insured_elsewhere_check.isChecked() else 0,
                    1 if self.disabled_benefit_check.isChecked() else 0,
                    1 if self.young_under_25_check.isChecked() else 0,
                    1 if self.mother_under_30_check.isChecked() else 0,
                    1 if self.personal_allowance_check.isChecked() else 0,
                    self.monthly_tax_relief_spin.value()
                )
            )

        else:

            conn.execute(
                """
                UPDATE taxpayer_profiles
                SET
                    taxpayer_id=?,
                    tax_year=?,
                    tax_mode=?,
                    expense_ratio=?,
                    vat_mode=?,
                    pensioner=?,
                    insured_elsewhere=?,
                    disabled_benefit=?,
                    young_under_25=?,
                    mother_under_30=?,
                    personal_allowance=?,
                    monthly_tax_relief=?
                WHERE id=?
                """,
                (
                    taxpayer_id,
                    tax_year,
                    self.tax_mode_combo.currentText(),
                    int(
                        self.expense_ratio_combo.currentText()
                    ),
                    self.vat_mode_combo.currentText(),
                    1 if self.pensioner_check.isChecked() else 0,
                    1 if self.insured_elsewhere_check.isChecked() else 0,
                    1 if self.disabled_benefit_check.isChecked() else 0,
                    1 if self.young_under_25_check.isChecked() else 0,
                    1 if self.mother_under_30_check.isChecked() else 0,
                    1 if self.personal_allowance_check.isChecked() else 0,
                    self.monthly_tax_relief_spin.value(),
                    self.current_profile_id
                )
            )

        conn.commit()
        conn.close()

        self.load_profiles()

    def delete_profile(self):

        if self.current_profile_id is None:
            return

        conn = get_connection()

        conn.execute(
            """
            DELETE FROM taxpayer_profiles
            WHERE id = ?
            """,
            (
                self.current_profile_id,
            )
        )

        conn.commit()
        conn.close()

        self.new_profile()
        self.load_profiles()

    def load_profiles(self):

        conn = get_connection()

        rows = conn.execute(
            """
            SELECT
                p.id,
                t.name,
                p.tax_year,
                p.tax_mode,
                p.expense_ratio,
                p.vat_mode,
                p.pensioner
            FROM taxpayer_profiles p
            JOIN taxpayers t
                ON p.taxpayer_id = t.id
            ORDER BY t.name, p.tax_year
            """
        ).fetchall()

        conn.close()

        self.table.setRowCount(len(rows))

        for row_idx, row in enumerate(rows):

            self.table.setItem(
                row_idx,
                0,
                QTableWidgetItem(str(row["id"]))
            )

            self.table.setItem(
                row_idx,
                1,
                QTableWidgetItem(row["name"])
            )

            self.table.setItem(
                row_idx,
                2,
                QTableWidgetItem(str(row["tax_year"]))
            )

            self.table.setItem(
                row_idx,
                3,
                QTableWidgetItem(row["tax_mode"])
            )

            self.table.setItem(
                row_idx,
                4,
                QTableWidgetItem(str(row["expense_ratio"]))
            )

            self.table.setItem(
                row_idx,
                5,
                QTableWidgetItem(row["vat_mode"])
            )

            self.table.setItem(
                row_idx,
                6,
                QTableWidgetItem(
                    "Igen" if row["pensioner"] else "Nem"
                )
            )

        self.table.resizeColumnsToContents()

    def load_selected_profile(self, row, column):

        profile_id = int(
            self.table.item(row, 0).text()
        )

        conn = get_connection()

        profile = conn.execute(
            """
            SELECT *
            FROM taxpayer_profiles
            WHERE id = ?
            """,
            (
                profile_id,
            )
        ).fetchone()

        conn.close()

        if profile is None:
            return

        self.current_profile_id = profile_id

        index = self.taxpayer_combo.findData(
            profile["taxpayer_id"]
        )

        if index >= 0:
            self.taxpayer_combo.setCurrentIndex(
                index
            )

        self.year_combo.setCurrentText(
            str(profile["tax_year"])
        )

        self.tax_mode_combo.setCurrentText(
            profile["tax_mode"]
        )

        self.expense_ratio_combo.setCurrentText(
            str(profile["expense_ratio"])
        )

        self.vat_mode_combo.setCurrentText(
            profile["vat_mode"]
        )

        self.pensioner_check.setChecked(
            bool(profile["pensioner"])
        )

        self.insured_elsewhere_check.setChecked(
            bool(profile["insured_elsewhere"])
        )

        self.disabled_benefit_check.setChecked(
            bool(profile["disabled_benefit"])
        )

        self.young_under_25_check.setChecked(
            bool(profile["young_under_25"])
        )

        self.mother_under_30_check.setChecked(
            bool(profile["mother_under_30"])
        )

        self.personal_allowance_check.setChecked(
            bool(profile["personal_allowance"])
        )

        self.monthly_tax_relief_spin.setValue(
            profile["monthly_tax_relief"] or 0
        )
