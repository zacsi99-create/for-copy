"""Offline, read-only project checks. Run: python run_tests.py"""
import datetime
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
    "test_revenue_reconciliation.py",
)
REQUIRED = (
    "taxpayers", "taxpayer_profiles", "partners", "invoices",
    "invoice_payments", "tax_settings", "app_settings",
    "nav_connections", "import_logs",
)


def syntax_check():
    errors = []
    count = 0
    for path in sorted(ROOT.rglob("*.py")):
        if any(x in {".venv", "venv", "__pycache__", "build", "dist"}
               for x in path.relative_to(ROOT).parts):
            continue
        count += 1
        try:
            compile(path.read_bytes(), str(path), "exec")
        except Exception as exc:
            errors.append(f"{path.relative_to(ROOT)}: {exc}")
    return ("ERROR", "\n".join(errors)) if errors else ("OK", f"{count} fájl")


def database_check():
    db = ROOT / "atalanyado_pro.db"
    if not db.exists():
        return "SKIPPED", "Adatbázis nem található, nem hozunk létre újat."
    conn = sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        missing = sorted(set(REQUIRED) - tables)
        if integrity != "ok" or missing:
            return "ERROR", f"Integritás: {integrity}; hiányzó táblák: {missing}"
        return "OK", "SQLite integritás és alaptáblák megfelelőek."
    finally:
        conn.close()


def run_test(name):
    if not (ROOT / name).is_file():
        return "SKIPPED", "Tesztfájl hiányzik."
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        p = subprocess.run([sys.executable, name], cwd=ROOT, env=env,
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=90)
        return ("OK" if p.returncode == 0 else "ERROR"), (
            p.stdout + "\n" + p.stderr).strip()
    except subprocess.TimeoutExpired:
        return "ERROR", "90 másodperces időtúllépés"


def main():
    results = []
    for name, function in [("Python szintaxis", syntax_check),
                           ("SQLite (csak olvasás)", database_check)] + [
                               (name, lambda n=name: run_test(n)) for name in TESTS]:
        try:
            status, detail = function()
        except Exception as exc:
            status, detail = "ERROR", str(exc)
        results.append((name, status, detail))
        print(f"[{status}] {name}")

    # Az XSD-séma nem kötelező az éles NAV-kérésekhez.
    results.append(("NAV XSD", "SKIPPED", "Opcionális fejlesztői ellenőrzés"))
    logs = ROOT / "test_logs"
    logs.mkdir(exist_ok=True)
    path = logs / ("offline_tests_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".log")
    path.write_text("\n\n".join(f"[{status}] {name}\n{detail}" for name, status, detail in results), encoding="utf-8")
    print(f"Napló: {path}")
    print("Éles NAV-kérés és adatbázis-módosítás nem történt.")
    return int(any(status == "ERROR" for _, status, _ in results))


if __name__ == "__main__":
    sys.exit(main())
