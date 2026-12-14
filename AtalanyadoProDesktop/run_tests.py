"""Átalányadó Pro Desktop: biztonságos, offline tesztfuttató.

Futtatás a projekt gyökeréből: python run_tests.py
Nem inicializálja vagy módosítja az éles SQLite-adatbázist,
nem létesít NAV-kapcsolatot, és nem indítja a GUI-t.
"""

import argparse
import datetime as dt
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parent
TEST_NAMES = (
    "test_nav_api.py",
    "test_nav_invoice_parser.py",
    "test_revenue_reconciliation.py",
)
REQUIRED_TABLES = (
    "taxpayers", "taxpayer_profiles", "partners", "invoices",
    "invoice_payments", "tax_settings", "app_settings",
    "nav_connections", "import_logs",
)


def syntax_check():
    errors = []
    count = 0
    for path in sorted(ROOT.rglob("*.py")):
        if any(part in {".venv", "venv", "__pycache__", "build", "dist", "test_logs"}
               for part in path.relative_to(ROOT).parts):
            continue
        count += 1
        try:
            compile(path.read_bytes(), str(path), "exec")
        except Exception as exc:
            errors.append(f"{path.relative_to(ROOT)}: {exc}")
    if errors:
        return "ERROR", "\n".join(errors)
    return "OK", f"{count} Python-fájl szintaktikailag megfelelő."


def database_check():
    path = ROOT / "atalanyado_pro.db"
    if not path.is_file():
        return "SKIPPED", "Nincs helyi adatbázis; nem hoztunk létre újat."
    # URI mode=ro: kizárólag olvasás, migráció és PRAGMA-módosítás nélkül.
    uri = path.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=10)
    try:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        names = {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        missing = sorted(set(REQUIRED_TABLES) - names)
        issues = []
        if integrity != "ok":
            issues.append(f"SQLite integritás: {integrity}")
        if missing:
            issues.append("Hiányzó táblák: " + ", ".join(missing))
        return ("ERROR", "; ".join(issues)) if issues else (
            "OK", "SQLite integritás megfelelő; alap táblák elérhetők.")
    finally:
        conn.close()


def run_test(filename, timeout):
    path = ROOT / filename
    if not path.is_file():
        return "SKIPPED", f"Hiányzó tesztfájl: {filename}"
    try:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run(
            [sys.executable, str(path)], cwd=str(ROOT), env=env,
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout, check=False,
        )
        output = (result.stdout + "\n" + result.stderr).strip()
        return ("OK" if result.returncode == 0 else "ERROR"), (
            output or f"Kilépési kód: {result.returncode}")
    except subprocess.TimeoutExpired:
        return "ERROR", f"Időtúllépés: {timeout} másodperc"
    except Exception as exc:
        return "ERROR", f"Tesztindítási hiba: {exc}"


def main():
    parser = argparse.ArgumentParser(description="Átalányadó Pro offline tesztek")
    parser.add_argument("--timeout", type=int, default=90,
                        help="Időkorlát tesztenként másodpercben (alap: 90)")
    parser.add_argument("--with-schema", action="store_true",
                        help="Helyi XSD-teszt futtatása, ha a sémák rendelkezésre állnak")
    args = parser.parse_args()
    if not 5 <= args.timeout <= 600:
        parser.error("A timeout 5 és 600 másodperc között lehet.")

    entries = []
    def add(name, func):
        try:
            status, detail = func()
        except Exception:
            status, detail = "ERROR", traceback.format_exc()
        entries.append((name, status, detail))
        print(f"[{status}] {name}", flush=True)

    add("Python szintaxis", syntax_check)
    add("SQLite (csak olvasás)", database_check)
    for name in TEST_NAMES:
        add(name, lambda n=name: run_test(n, args.timeout))

    if args.with_schema:
        required = ("invoiceApi.xsd", "invoiceBase.xsd", "invoiceData.xsd", "common.xsd")
        missing = [x for x in required if not (ROOT / "nav_schemas" / x).is_file()]
        if missing:
            entries.append(("NAV XSD", "SKIPPED", "Hiányzó fájlok: " + ", ".join(missing)))
            print("[SKIPPED] NAV XSD")
        else:
            add("NAV XSD", lambda: run_test("test_nav_schema.py", args.timeout))
    else:
        entries.append(("NAV XSD", "SKIPPED", "Opcionális: --with-schema"))
        print("[SKIPPED] NAV XSD")

    counts = {status: sum(1 for _, s, _ in entries if s == status)
              for status in ("OK", "ERROR", "SKIPPED")}
    print("\nÖsszesítés: " + ", ".join(f"{key}={value}" for key, value in counts.items()))

    # Napló csak a futtatás után, a projekt saját test_logs mappájába.
    log_dir = ROOT / "test_logs"
    log_dir.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    log_path = log_dir / f"offline_tests_{stamp}.log"
    lines = ["ÁTALÁNYADÓ PRO - OFFLINE TESZT", f"Időpont: {dt.datetime.now().isoformat()}", ""]
    for name, status, detail in entries:
        lines.extend((f"[{status}] {name}", detail, ""))
    lines.append("Összesítés: " + repr(counts))
    log_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Napló: {log_path}")
    print("Nem futott éles NAV-kérés, GUI-indítás vagy adatbázis-migráció.")
    return 1 if counts["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
