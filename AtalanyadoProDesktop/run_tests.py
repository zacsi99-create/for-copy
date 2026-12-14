import sys
import subprocess
import compileall
import sqlite3
from pathlib import Path
from datetime import datetime


BASE_DIR = Path(__file__).resolve().parent
LOG_DIR = BASE_DIR / "test_logs"

LOG_DIR.mkdir(exist_ok=True)

LOG_FILE = LOG_DIR / (
    "test_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + ".log"
)


class TestRunner:

    def __init__(self):
        self.results = []
        self.log_lines = []

    def log(self, message):
        print(message)
        self.log_lines.append(message)

    def add_result(self, name, status, details=""):
        self.results.append({
            "name": name,
            "status": status,
            "details": details
        })

        self.log(
            f"[{status}] {name}"
        )

        if details:
            self.log(details)

    def run_command(self, name, command):

        self.log(f"\nTESZT: {name}")

        try:
            result = subprocess.run(
                command,
                cwd=BASE_DIR,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120
            )

            output = (
                result.stdout
                + "\n"
                + result.stderr
            ).strip()

            if result.returncode == 0:
                self.add_result(
                    name,
                    "OK",
                    output
                )
            else:
                self.add_result(
                    name,
                    "ERROR",
                    output
                )

        except subprocess.TimeoutExpired:
            self.add_result(
                name,
                "ERROR",
                "A teszt időtúllépéssel leállt."
            )

        except Exception as ex:
            self.add_result(
                name,
                "ERROR",
                str(ex)
            )

    def test_python_syntax(self):

        self.log("\nPython szintaktikai ellenőrzés")

        files = [
            path
            for path in BASE_DIR.rglob("*.py")
            if "__pycache__" not in path.parts
        ]

        errors = []

        for path in files:
            try:
                source = path.read_bytes()
                compile(
                    source,
                    str(path),
                    "exec"
                )
            except Exception as ex:
                errors.append(
                    f"{path.name}: {ex}"
                )

        if errors:
            self.add_result(
                "Python szintaxis",
                "ERROR",
                "\n".join(errors)
            )
        else:
            self.add_result(
                "Python szintaxis",
                "OK",
                f"{len(files)} fájl ellenőrizve."
            )

    def test_database_structure(self):

        self.log("\nSQLite adatbázis ellenőrzés")

        db_file = BASE_DIR / "atalanyado_pro.db"

        if not db_file.exists():
            self.add_result(
                "SQLite adatbázis",
                "SKIPPED",
                "Az adatbázis még nem létezik."
            )
            return

        required_tables = [
            "taxpayers",
            "taxpayer_profiles",
            "partners",
            "invoices",
            "invoice_payments",
            "tax_settings",
            "app_settings",
            "nav_connections",
            "import_logs",
            "insurance_periods"
        ]

        try:
            conn = sqlite3.connect(
                f"file:{db_file.as_posix()}?mode=ro",
                uri=True
            )

            try:
                integrity = conn.execute(
                    "PRAGMA integrity_check"
                ).fetchone()[0]

                rows = conn.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                    """
                ).fetchall()

                existing = {
                    row[0]
                    for row in rows
                }

            finally:
                conn.close()

            missing = [
                name
                for name in required_tables
                if name not in existing
            ]

            if integrity != "ok":
                self.add_result(
                    "SQLite adatbázis",
                    "ERROR",
                    integrity
                )

            elif missing:
                self.add_result(
                    "SQLite adatbázis",
                    "ERROR",
                    "Hiányzó táblák: "
                    + ", ".join(missing)
                )

            else:
                self.add_result(
                    "SQLite adatbázis",
                    "OK",
                    "Adatbázis integritása megfelelő."
                )

        except Exception as ex:
            self.add_result(
                "SQLite adatbázis",
                "ERROR",
                str(ex)
            )

    def test_nav_modules(self):

        tests = [
            "test_nav_api.py",
            "test_nav_invoice_parser.py"
        ]

        for filename in tests:

            path = BASE_DIR / filename

            if not path.exists():
                self.add_result(
                    filename,
                    "SKIPPED",
                    "Tesztfájl hiányzik."
                )
                continue

            self.run_command(
                filename,
                [
                    sys.executable,
                    filename
                ]
            )

    def test_nav_schemas(self):

        schema_dir = BASE_DIR / "nav_schemas"

        required = [
            "invoiceApi.xsd",
            "invoiceData.xsd",
            "invoiceBase.xsd",
            "common.xsd"
        ]

        missing = [
            name
            for name in required
            if not (schema_dir / name).exists()
        ]

        if missing:
            self.add_result(
                "NAV XSD",
                "SKIPPED",
                "Hiányzó sémák: "
                + ", ".join(missing)
            )
            return

        if not (
            BASE_DIR / "test_nav_schema.py"
        ).exists():
            self.add_result(
                "NAV XSD",
                "SKIPPED",
                "A tesztfájl hiányzik."
            )
            return

        self.run_command(
            "NAV XSD",
            [
                sys.executable,
                "test_nav_schema.py"
            ]
        )

    def save_log(self):

        LOG_FILE.write_text(
            "\n".join(self.log_lines),
            encoding="utf-8"
        )

        print(
            f"\nNapló mentve: {LOG_FILE}"
        )

    def run(self):

        self.log(
            "ÁTALÁNYADÓ PRO DESKTOP - TESZTEK"
        )

        self.log(
            datetime.now().isoformat()
        )

        self.test_python_syntax()
        self.test_database_structure()
        self.test_nav_modules()
        self.test_nav_schemas()

        ok = sum(
            r["status"] == "OK"
            for r in self.results
        )

        errors = sum(
            r["status"] == "ERROR"
            for r in self.results
        )

        skipped = sum(
            r["status"] == "SKIPPED"
            for r in self.results
        )

        self.log("\nÖSSZESÍTÉS")

        self.log(f"Sikeres: {ok}")
        self.log(f"Hibás: {errors}")
        self.log(f"Kihagyott: {skipped}")

        self.save_log()

        return errors == 0


if __name__ == "__main__":

    runner = TestRunner()

    success = runner.run()

    sys.exit(0 if success else 1)
