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
    QSpinBox,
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

        self.main_activity_check = QCheckBox(
            "Főállású egyéni vállalkozó"
        )

        self.pensioner_check = QCheckBox(
            "Nyugdíjas"
        )

        self.insured_elsewhere_check = QCheckBox(
            "36 órás munkaviszony"
        )

        self.student_full_time_check = QCheckBox(
            "Nappali tagozatos hallgató"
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

        self.children_count_spin = QSpinBox()
        self.children_count_spin.setRange(0, 20)

        self.eligible_children_count_spin = (
            QSpinBox()
        )

        self.eligible_children_count_spin.setRange(
            0,
            20
        )

        self.family_allowance_mode_combo = (
            QComboBox()
        )

        self.family_allowance_mode_combo.addItems([
            "AUTO",
            "MANUAL"
        ])

        self.family_allowance_override_spin = (
            QDoubleSpinBox()
        )

        self.family_allowance_override_spin.setRange(
            0,
            999999999
        )

        self.family_allowance_override_spin.setDecimals(
            0
        )

        self.new_button = QPushButton("Új")
        self.save_button = QPushButton("Mentés")
        self.delete_button = QPushButton("Törlés")

        self.table = QTableWidget()

        self.table.setColumnCount(8)

        self.table.setHorizontalHeaderLabels([
            "ID",
            "Vállalkozó",
            "Év",
            "Adózás",
            "Költség %",
            "ÁFA",
            "Főállás",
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
            self.main_activity_check
        )

        form.addRow(
            self.pensioner_check
        )

        form.addRow(
            self.insured_elsewhere_check
        )

        form.addRow(
            self.student_full_time_check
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
            "Gyermekek száma",
            self.children_count_spin
        )

        form.addRow(
            "Kedvezményezett gyermekek",
            self.eligible_children_count_spin
        )

        form.addRow(
            "Családi kedvezmény mód",
            self.family_allowance_mode_combo
        )

        form.addRow(
            "Kézi családi kedvezmény / hó",
            self.family_allowance_override_spin
        )

        buttons = QHBoxLayout()

        buttons.addWidget(self.new_button)
        buttons.addWidget(self.save_button)
        buttons.addWidget(self.delete_button)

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
            SELECT id, name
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

        self.main_activity_check.setChecked(
            True
        )

        self.pensioner_check.setChecked(
            False
        )

        self.insured_elsewhere_check.setChecked(
            False
        )

        self.student_full_time_check.setChecked(
            False
        )

        self.disabled_benefit_check.setChecked(
            False
        )

        self.young_under_25_check.setChecked(
            False
        )

        self.mother_under_30_check.setChecked(
            False
        )

        self.children_count_spin.setValue(0)

        self.eligible_children_count_spin.setValue(
            0
        )

        self.family_allowance_mode_combo.setCurrentText(
            "AUTO"
        )

        self.family_allowance_override_spin.setValue(
            0
        )

    def save_profile(self):

        if self.taxpayer_combo.count() == 0:
            return

        taxpayer_id = (
            self.taxpayer_combo.currentData()
        )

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

        values = (

            taxpayer_id,

            tax_year,

            self.tax_mode_combo.currentText(),

            int(
                self.expense_ratio_combo.currentText()
            ),

            self.vat_mode_combo.currentText(),

            int(
                self.main_activity_check.isChecked()
            ),

            int(
                self.pensioner_check.isChecked()
            ),

            int(
                self.insured_elsewhere_check.isChecked()
            ),

            int(
                self.student_full_time_check.isChecked()
            ),

            int(
                self.disabled_benefit_check.isChecked()
            ),

            int(
                self.young_under_25_check.isChecked()
            ),

            int(
                self.mother_under_30_check.isChecked()
            ),

            self.children_count_spin.value(),

            self.eligible_children_count_spin.value(),

            self.family_allowance_mode_combo.currentText(),

            self.family_allowance_override_spin.value()
        )

        if (
            self.current_profile_id is None
            and existing
        ):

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
                    main_activity,
                    pensioner,
                    insured_elsewhere,
                    student_full_time,
                    disabled_benefit,
                    young_under_25,
                    mother_under_30,
                    children_count,
                    eligible_children_count,
                    family_allowance_mode,
                    family_allowance_override
                )
                VALUES
                (
                    ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
                )
                """,
                values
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
                    main_activity=?,
                    pensioner=?,
                    insured_elsewhere=?,
                    student_full_time=?,
                    disabled_benefit=?,
                    young_under_25=?,
                    mother_under_30=?,
                    children_count=?,
                    eligible_children_count=?,
                    family_allowance_mode=?,
                    family_allowance_override=?
                WHERE id=?
                """,
                values + (
                    self.current_profile_id,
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
                p.main_activity,
                p.pensioner
            FROM taxpayer_profiles p
            JOIN taxpayers t
                ON p.taxpayer_id = t.id
            ORDER BY t.name, p.tax_year
            """
        ).fetchall()

        conn.close()

        self.table.setRowCount(
            len(rows)
        )

        for row_idx, row in enumerate(rows):

            values = [
                str(row["id"]),
                row["name"],
                str(row["tax_year"]),
                row["tax_mode"],
                str(row["expense_ratio"]),
                row["vat_mode"],
                "Igen" if row["main_activity"] else "Nem",
                "Igen" if row["pensioner"] else "Nem"
            ]

            for col_idx, value in enumerate(values):

                self.table.setItem(
                    row_idx,
                    col_idx,
                    QTableWidgetItem(value)
                )

        self.table.resizeColumnsToContents()

    def load_selected_profile(
        self,
        row,
        column
    ):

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

        self.main_activity_check.setChecked(
            bool(profile["main_activity"])
        )

        self.pensioner_check.setChecked(
            bool(profile["pensioner"])
        )

        self.insured_elsewhere_check.setChecked(
            bool(profile["insured_elsewhere"])
        )

        self.student_full_time_check.setChecked(
            bool(profile["student_full_time"])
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

        self.children_count_spin.setValue(
            profile["children_count"] or 0
        )

        self.eligible_children_count_spin.setValue(
            profile["eligible_children_count"] or 0
        )

        self.family_allowance_mode_combo.setCurrentText(
            profile["family_allowance_mode"] or "AUTO"
        )

        self.family_allowance_override_spin.setValue(
            profile["family_allowance_override"] or 0
        )
