"""Átalányadó Pro Desktop: offline ellenőrzések.

Futtatás: python run_tests.py
Nem indít éles NAV-kérést, nem futtat adatbázis-migrációt.
"""
import datetime as dt
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
TESTS = (
    "test_nav_api.py",
    "test_nav_invoice_parser.py",
    "test_nav_invoice_review.py",
    "test_nav_review_excel.py",
    "test_revenue_reconciliation.py",
)
REQUIRED_TABLES = (
    "taxpayers", "taxpayer_profiles", "partners", "invoices",
    "invoice_payments", "tax_settings", "app_settings",
    "nav_connections", "import_logs",
)


def check_syntax():
    errors = []
    count = 0
    excluded = {".venv", "venv", "__pycache__", "build", "dist", "test_logs"}
    for path in sorted(ROOT.rglob("*.py")):
        if any(part in excluded for part in path.relative_to(ROOT).parts):
            continue
        count += 1
        try:
            compile(path.read_bytes(), str(path), "exec")
        except Exception as exc:
            errors.append(f"{path.relative_to(ROOT)}: {exc}")
    return ("ERROR", "\n".join(errors)) if errors else ("OK", f"{count} Python-fájl")


def check_database():
    db = ROOT / "atalanyado_pro.db"
    if not db.is_file():
        return "SKIPPED", "Az adatbázis nem található."
    connection = sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        tables = {row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        missing = sorted(set(REQUIRED_TABLES) - tables)
        if integrity != "ok" or missing:
            return "ERROR", f"Integritás: {integrity}; hiányzó táblák: {missing}"
        return "OK", "SQLite integritás és alaptáblák megfelelőek."
    finally:
        connection.close()


def run_test(filename):
    if not (ROOT / filename).is_file():
        return "SKIPPED", "Tesztfájl hiányzik."
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        process = subprocess.run(
            [sys.executable, str(ROOT / filename)],
            cwd=ROOT, env=env, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=90,
        )
        detail = (process.stdout + "\n" + process.stderr).strip()
        return ("OK" if process.returncode == 0 else "ERROR"), (
            detail or f"Kilépési kód: {process.returncode}")
    except subprocess.TimeoutExpired:
        return "ERROR", "90 másodperces időtúllépés"


def main():
    checks = [("Python szintaxis", check_syntax),
              ("SQLite (csak olvasás)", check_database)]
    checks.extend((name, lambda filename=name: run_test(filename)) for name in TESTS)
    results = []
    for name, check in checks:
        try:
            status, detail = check()
        except Exception as exc:
            status, detail = "ERROR", str(exc)
        results.append((name, status, detail))
        print(f"[{status}] {name}", flush=True)

    results.append(("NAV XSD", "SKIPPED", "Nem kötelező offline teszt"))
    print("[SKIPPED] NAV XSD")
    counts = {status: sum(item[1] == status for item in results)
              for status in ("OK", "ERROR", "SKIPPED")}
    logs = ROOT / "test_logs"
    logs.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    log_path = logs / f"offline_tests_{stamp}.log"
    log_path.write_text(
        "\n\n".join(f"[{status}] {name}\n{detail}" for name, status, detail in results)
        + "\n\nÖsszesítés: " + str(counts), encoding="utf-8"
    )
    print(f"Összesítés: {counts}")
    print(f"Napló: {log_path}")
    print("Éles NAV-kérés és adatbázis-módosítás nem történt.")
    return 1 if counts["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
