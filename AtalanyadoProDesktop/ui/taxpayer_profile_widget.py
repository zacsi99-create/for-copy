self.main_activity_check = QCheckBox(
    "Főállású egyéni vállalkozó"
)

self.family_allowance_mode_combo = QComboBox()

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
