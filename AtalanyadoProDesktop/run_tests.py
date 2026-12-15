"""Atalanyado Pro Desktop: offline, non-destructive test runner.
Run in project root: python run_tests.py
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
    "test_nav_import_service.py",
    "test_insurance_periods.py",
    "test_tax_engine.py",
    "test_revenue_reconciliation.py",
    "test_project_contracts.py",
)
TABLES = (
    "taxpayers", "taxpayer_profiles", "partners", "invoices",
    "invoice_payments", "tax_settings", "app_settings",
    "nav_connections", "import_logs",
)


def syntax_check():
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
    return ("ERROR", "\n".join(errors)) if errors else ("OK", f"{count} Python-fajl ellenorizve")


def database_check():
    db = ROOT / "atalanyado_pro.db"
    if not db.is_file():
        return "SKIPPED", "Adatbazis nem talalhato; nem hoztunk letre ujat."
    connection = sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        names = {row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        missing = sorted(set(TABLES) - names)
        if integrity != "ok" or missing:
            return "ERROR", f"Integritas: {integrity}; hianyzo tablak: {missing}"
        return "OK", "SQLite integritas es alaptablak megfeleloek."
    finally:
        connection.close()


def run_test(filename):
    if not (ROOT / filename).is_file():
        return "SKIPPED", "Tesztfajl hianyzik."
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        result = subprocess.run(
            [sys.executable, str(ROOT / filename)], cwd=ROOT,
            env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=90,
        )
        output = (result.stdout + "\n" + result.stderr).strip()
        return ("OK" if result.returncode == 0 else "ERROR"), (
            output or f"Kilepesi kod: {result.returncode}")
    except subprocess.TimeoutExpired:
        return "ERROR", "90 masodperces idotullepes"


def main():
    checks = [("Python szintaxis", syntax_check),
              ("SQLite (csak olvasas)", database_check)]
    checks.extend((name, lambda filename=name: run_test(filename)) for name in TESTS)
    results = []
    for name, check in checks:
        try:
            status, detail = check()
        except Exception as exc:
            status, detail = "ERROR", str(exc)
        results.append((name, status, detail))
        print(f"[{status}] {name}", flush=True)
    results.append(("NAV XSD", "SKIPPED", "Opcionális fejlesztoi ellenorzes"))
    print("[SKIPPED] NAV XSD")
    counts = {status: sum(item[1] == status for item in results)
              for status in ("OK", "ERROR", "SKIPPED")}
    logs = ROOT / "test_logs"
    logs.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    log_path = logs / f"offline_tests_{stamp}.log"
    log_path.write_text(
        "\n\n".join(f"[{status}] {name}\n{detail}" for name, status, detail in results)
        + "\n\nOsszesites: " + str(counts), encoding="utf-8"
    )
    print(f"Osszesites: {counts}")
    print(f"Naplo: {log_path}")
    print("Eles NAV-keres es adatbazis-migracio nem tortent.")
    return 1 if counts["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
