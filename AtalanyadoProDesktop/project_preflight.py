"""Átalányadó Pro Desktop: fájl- és kapcsolati ellenőrzés, hálózat nélkül.

Futtatás: python project_preflight.py
Nem olvas NAV-jelszavakat, nem módosít adatbázist.
"""
import ast
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODULES = {
    "Indítás": ["main.py", "database.py", "app_context.py", "ui/main_window.py"],
    "Alapképernyők": ["ui/dashboard_widget.py", "ui/taxpayers_widget.py",
                       "ui/taxpayer_profile_widget.py", "ui/partners_widget.py",
                       "ui/invoices_widget.py", "ui/payments_widget.py",
                       "ui/calculator_widget.py", "ui/settings_widget.py"],
    "Jogviszony és bevétel": ["insurance_periods.py", "ui/insurance_periods_widget.py",
                             "revenue_reconciliation.py", "ui/revenue_register_widget.py",
                             "tax_engine.py"],
    "NAV": ["nav_api_client.py", "nav_online_invoice_service.py",
            "nav_invoice_parser.py", "nav_invoice_review.py",
            "nav_import_service.py", "nav_review_excel.py", "ui/import_widget.py"],
    "Tesztek": ["run_tests.py", "test_tax_engine.py", "test_insurance_periods.py",
               "test_revenue_reconciliation.py", "test_nav_invoice_parser.py",
               "test_nav_invoice_review.py", "test_nav_import_service.py",
               "test_nav_review_excel.py", "test_nav_api.py"],
}
REQUIRED_TABLES = {"taxpayers", "taxpayer_profiles", "partners", "invoices",
                   "invoice_payments", "tax_settings", "app_settings",
                   "nav_connections", "import_logs"}


def inspect_file(path):
    if not path.is_file():
        return "MISSING", "Fájl hiányzik"
    try:
        ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    except (SyntaxError, UnicodeError) as exc:
        return "ERROR", f"Szintaktikai/karakterkódolási hiba: {exc}"
    return "OK", "Szintaxis megfelelő"


def inspect_database():
    path = ROOT / "atalanyado_pro.db"
    if not path.is_file():
        return "SKIPPED", "Adatbázis nem található"
    connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        status = connection.execute("PRAGMA integrity_check").fetchone()[0]
        tables = {r[0] for r in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        missing = sorted(REQUIRED_TABLES - tables)
        if status != "ok" or missing:
            return "ERROR", f"Integritás: {status}; hiányzó táblák: {missing}"
        return "OK", "Integritás és alapvető táblák rendben"
    finally:
        connection.close()


def main():
    checks = []
    for group, names in MODULES.items():
        for name in names:
            status, detail = inspect_file(ROOT / name)
            checks.append({"group": group, "file": name, "status": status, "detail": detail})
            print(f"[{status}] {name}")
    try:
        status, detail = inspect_database()
    except Exception as exc:
        status, detail = "ERROR", f"SQLite olvasási hiba: {exc}"
    checks.append({"group": "Adatbázis", "file": "atalanyado_pro.db", "status": status, "detail": detail})
    print(f"[{status}] SQLite: {detail}")
    counts = {name: sum(x["status"] == name for x in checks)
              for name in ("OK", "MISSING", "ERROR", "SKIPPED")}
    report = {"generated_at": datetime.now().isoformat(), "counts": counts, "checks": checks,
              "note": "Csak fájlstruktúra, szintaxis és SQLite integritás. Nem igazolja az adószámításokat vagy a NAV kapcsolatot."}
    destination = ROOT / "test_logs"
    destination.mkdir(exist_ok=True)
    path = destination / "project_preflight.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Összesítés: {counts}")
    print(f"Riport: {path}")
    return 1 if counts["MISSING"] or counts["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
