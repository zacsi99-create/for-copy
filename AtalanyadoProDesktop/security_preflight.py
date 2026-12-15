"""Átalányadó Pro Desktop: offline, read-only security preflight.

Run: python security_preflight.py
Checks source structure and SQLite schema without reading credential values.
Does not connect to NAV, modify the database, or certify production safety.
"""

import ast
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def finding(code, severity, description, action):
    return {"code": code, "severity": severity,
            "description": description, "action": action}


def parse_source(relative):
    path = ROOT / relative
    if not path.is_file():
        return None
    return ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))


def check_source(results):
    nav = parse_source("nav_online_invoice_service.py")
    if nav is None:
        results.append(finding("NAV_SERVICE_MISSING", "BLOCKER",
            "A NAV API-szolgáltatás fájlja hiányzik.",
            "Állítsd helyre a nav_online_invoice_service.py fájlt."))
    else:
        strings = [node.value for node in ast.walk(nav)
                   if isinstance(node, ast.Constant) and isinstance(node.value, str)]
        if any("@localhost" in value or "00000000" in value for value in strings):
            results.append(finding("NAV_SOFTWARE_PLACEHOLDER", "BLOCKER",
                "Fejlesztői helyőrző szerepel a NAV-kliensben.",
                "Ellenőrzött, valós szoftverfejlesztői adatok szükségesek."))
        # A tanúsítvány-ellenőrzés kikapcsolásának egyszerű AST-ellenőrzése.
        for node in ast.walk(nav):
            if isinstance(node, ast.keyword) and node.arg == "verify":
                if isinstance(node.value, ast.Constant) and node.value.value is False:
                    results.append(finding("TLS_VERIFY_DISABLED", "BLOCKER",
                        "A NAV-kliens egyik kérése kikapcsolja a TLS-ellenőrzést.",
                        "Távolítsd el a verify=False beállítást."))
                    break

    widget = parse_source("ui/import_widget.py")
    if widget is None:
        results.append(finding("NAV_WIDGET_MISSING", "BLOCKER",
            "A NAV-import felülete hiányzik.",
            "Állítsd helyre az ui/import_widget.py fájlt."))
    else:
        for node in ast.walk(widget):
            if isinstance(node, ast.Assign):
                if any(isinstance(target, ast.Name) and target.id == "ENABLE_DATABASE_IMPORT"
                       for target in node.targets):
                    if isinstance(node.value, ast.Constant) and node.value.value is True:
                        results.append(finding("DATABASE_IMPORT_ENABLED", "BLOCKER",
                            "Az éles NAV-import engedélyező kapcsolója aktív.",
                            "Az ellenőrzött integrációig tiltsd az adatbázis-mentést."))

    if not (ROOT / "run_tests.py").is_file():
        results.append(finding("TEST_RUNNER_MISSING", "WARNING",
            "A központi tesztfuttató hiányzik.",
            "Másold a run_tests.py fájlt a projekt gyökerébe."))


def check_database(results):
    db = ROOT / "atalanyado_pro.db"
    if not db.is_file():
        results.append(finding("DATABASE_ABSENT", "INFO",
            "A projekt adatbázisa ezen a gépen nem található.",
            "A fejlesztőgépen ismételd meg az ellenőrzést."))
        return

    # URI read-only mode: neither creates nor migrates the database.
    conn = sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True, timeout=10)
    try:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            results.append(finding("DATABASE_INTEGRITY", "BLOCKER",
                "Az SQLite integritásellenőrzés hibát jelzett.",
                "Készíts biztonsági mentést, és vizsgáld meg az adatbázist."))
        tables = {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        if "nav_connections" in tables:
            columns = {row[1] for row in conn.execute("PRAGMA table_info(nav_connections)")}
            if {"password", "signature_key", "exchange_key"} & columns:
                results.append(finding("NAV_SECRET_STORAGE", "BLOCKER",
                    "A NAV-jelszó/kulcs mezők közvetlenül az SQLite-sémában szerepelnek; a titkosítás nem igazolt.",
                    "Windows DPAPI vagy Credential Manager alapú titoktárolás és biztonságos migráció szükséges."))
        else:
            results.append(finding("NAV_CONNECTIONS_MISSING", "WARNING",
                "Hiányzik a nav_connections tábla.",
                "Ellenőrizd a database.py migrációját biztonsági mentés után."))
    finally:
        conn.close()


def main():
    results = []
    try:
        check_source(results)
    except (SyntaxError, OSError, UnicodeError) as exc:
        results.append(finding("SOURCE_CHECK_FAILED", "BLOCKER",
            f"Forráskód-ellenőrzési hiba: {type(exc).__name__}",
            "Futtasd a python run_tests.py parancsot és javítsd a szintaxist."))
    try:
        check_database(results)
    except (sqlite3.Error, OSError) as exc:
        results.append(finding("DATABASE_CHECK_FAILED", "BLOCKER",
            f"Adatbázis-ellenőrzési hiba: {type(exc).__name__}",
            "Ellenőrizd a fájl elérhetőségét és a biztonsági mentést."))

    blockers = sum(x["severity"] == "BLOCKER" for x in results)
    print("Átalányadó Pro Desktop | Biztonsági előellenőrzés")
    for item in results:
        print(f"[{item['severity']}] {item['code']}: {item['description']}")
        print(f"  Teendő: {item['action']}")
    if not results:
        print("Nem találtam ismert statikus problémát. Ez nem biztonsági tanúsítás.")
    print("Éles NAV-import készültsége: NEM IGAZOLT" if not blockers
          else "Éles NAV-import készültsége: BLOKKOLVA")

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "blocker_count": blockers,
        "findings": results,
        "limitations": "Részleges statikus ellenőrzés. Nem vizsgál NAV-hitelesítést, éles XML-választ vagy titokértékeket.",
    }
    output = ROOT / "test_logs"
    output.mkdir(exist_ok=True)
    destination = output / "security_preflight.json"
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Riport: {destination}")
    return 1 if blockers else 0


if __name__ == "__main__":
    sys.exit(main())
