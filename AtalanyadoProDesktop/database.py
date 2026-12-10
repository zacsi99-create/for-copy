import sqlite3
from pathlib import Path
from datetime import datetime


BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "atalanyado_pro.db"

SCHEMA_VERSION = 3


def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


TABLES = {

    "taxpayers": """
        CREATE TABLE IF NOT EXISTS taxpayers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            tax_number TEXT,
            start_date TEXT,
            activity_name TEXT,
            activity_code TEXT,
            notes TEXT,
            active INTEGER DEFAULT 1
        )
    """,

    "taxpayer_profiles": """
        CREATE TABLE IF NOT EXISTS taxpayer_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            taxpayer_id INTEGER NOT NULL,
            tax_year INTEGER NOT NULL,
            tax_mode TEXT DEFAULT 'Átalányadózó',
            expense_ratio INTEGER,
            vat_mode TEXT,
            main_activity INTEGER DEFAULT 1,
            pensioner INTEGER DEFAULT 0,
            insured_elsewhere INTEGER DEFAULT 0,
            student_full_time INTEGER DEFAULT 0,
            disabled_benefit INTEGER DEFAULT 0,
            young_under_25 INTEGER DEFAULT 0,
            mother_under_30 INTEGER DEFAULT 0,
            personal_allowance INTEGER DEFAULT 0,
            children_count INTEGER DEFAULT 0,
            eligible_children_count INTEGER DEFAULT 0,
            family_allowance_mode TEXT DEFAULT 'AUTO',
            family_allowance_override REAL DEFAULT 0,
            family_allowance_amount REAL DEFAULT 0,
            monthly_tax_relief REAL DEFAULT 0,
            active INTEGER DEFAULT 1,
            young_under_25_start_date TEXT,
            young_under_25_end_date TEXT,
            mother_under_30_start_date TEXT,
            mother_under_30_end_date TEXT,
            personal_allowance_start_date TEXT,
            personal_allowance_end_date TEXT,
            FOREIGN KEY (taxpayer_id)
                REFERENCES taxpayers(id)
        )
    """,

    "partners": """
        CREATE TABLE IF NOT EXISTS partners (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            taxpayer_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            tax_number TEXT,
            email TEXT,
            phone TEXT,
            address TEXT,
            notes TEXT,
            FOREIGN KEY (taxpayer_id)
                REFERENCES taxpayers(id)
        )
    """,

    "invoices": """
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            taxpayer_id INTEGER NOT NULL,
            partner_id INTEGER,
            invoice_number TEXT NOT NULL,
            invoice_direction TEXT DEFAULT 'OUT',
            invoice_date TEXT NOT NULL,
            completion_date TEXT,
            due_date TEXT,
            gross_amount REAL NOT NULL,
            currency TEXT DEFAULT 'HUF',
            status TEXT DEFAULT 'Open',
            nav_transaction_id TEXT,
            nav_invoice_operation TEXT,
            source_system TEXT DEFAULT 'MANUAL',
            imported_at TEXT,
            notes TEXT,
            FOREIGN KEY (taxpayer_id)
                REFERENCES taxpayers(id),
            FOREIGN KEY (partner_id)
                REFERENCES partners(id)
        )
    """,

    "invoice_payments": """
        CREATE TABLE IF NOT EXISTS invoice_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            payment_date TEXT NOT NULL,
            amount REAL NOT NULL,
            statement_number TEXT,
            statement_date TEXT,
            notes TEXT,
            FOREIGN KEY (invoice_id)
                REFERENCES invoices(id)
        )
    """,

    "tax_settings": """
        CREATE TABLE IF NOT EXISTS tax_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tax_year INTEGER NOT NULL UNIQUE,
            minimum_wage REAL,
            guaranteed_wage REAL,
            annual_exempt_limit REAL,
            exempt_limit REAL,
            tb_rate REAL,
            social_rate REAL,
            income_tax_rate REAL,
            income_rate REAL,
            tax_credit_rate REAL,
            tb_minimum_base_multiplier REAL,
            social_minimum_base_multiplier REAL,
            family_allowance_1_child REAL,
            family_allowance_2_children REAL,
            family_allowance_3_children REAL,
            young_under_25_monthly_amount REAL,
            mother_under_30_monthly_amount REAL,
            personal_allowance_monthly_amount REAL,
            created_at TEXT,
            updated_at TEXT
        )
    """,

    "app_settings": """
        CREATE TABLE IF NOT EXISTS app_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ui_font_size INTEGER DEFAULT 12
        )
    """,

    "nav_connections": """
        CREATE TABLE IF NOT EXISTS nav_connections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            taxpayer_id INTEGER NOT NULL UNIQUE,
            technical_user TEXT,
            login_name TEXT,
            password TEXT,
            tax_number TEXT,
            signature_key TEXT,
            exchange_key TEXT,
            software_id TEXT,
            test_mode INTEGER DEFAULT 0,
            FOREIGN KEY (taxpayer_id)
                REFERENCES taxpayers(id)
        )
    """,

    "import_logs": """
        CREATE TABLE IF NOT EXISTS import_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            taxpayer_id INTEGER NOT NULL,
            import_type TEXT,
            import_started TEXT,
            import_finished TEXT,
            imported_count INTEGER DEFAULT 0,
            status TEXT,
            error_message TEXT,
            FOREIGN KEY (taxpayer_id)
                REFERENCES taxpayers(id)
        )
    """,

    "nav_exports": """
        CREATE TABLE IF NOT EXISTS nav_exports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            taxpayer_id INTEGER NOT NULL,
            tax_year INTEGER NOT NULL,
            export_type TEXT,
            generated_at TEXT,
            file_name TEXT,
            FOREIGN KEY (taxpayer_id)
                REFERENCES taxpayers(id)
        )
    """,

    "reports": """
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            taxpayer_id INTEGER NOT NULL,
            tax_year INTEGER,
            report_name TEXT,
            generated_at TEXT,
            file_name TEXT,
            FOREIGN KEY (taxpayer_id)
                REFERENCES taxpayers(id)
        )
    """,

    "schema_migrations": """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            version INTEGER NOT NULL UNIQUE,
            applied_at TEXT NOT NULL
        )
    """
}


COLUMNS = {

    "taxpayers": {
        "tax_number": "TEXT",
        "start_date": "TEXT",
        "activity_name": "TEXT",
        "activity_code": "TEXT",
        "notes": "TEXT",
        "active": "INTEGER DEFAULT 1"
    },

    "taxpayer_profiles": {
        "tax_mode": "TEXT DEFAULT 'Átalányadózó'",
        "expense_ratio": "INTEGER",
        "vat_mode": "TEXT",
        "main_activity": "INTEGER DEFAULT 1",
        "pensioner": "INTEGER DEFAULT 0",
        "insured_elsewhere": "INTEGER DEFAULT 0",
        "student_full_time": "INTEGER DEFAULT 0",
        "disabled_benefit": "INTEGER DEFAULT 0",
        "young_under_25": "INTEGER DEFAULT 0",
        "mother_under_30": "INTEGER DEFAULT 0",
        "personal_allowance": "INTEGER DEFAULT 0",
        "children_count": "INTEGER DEFAULT 0",
        "eligible_children_count": "INTEGER DEFAULT 0",
        "family_allowance_mode": "TEXT DEFAULT 'AUTO'",
        "family_allowance_override": "REAL DEFAULT 0",
        "family_allowance_amount": "REAL DEFAULT 0",
        "monthly_tax_relief": "REAL DEFAULT 0",
        "active": "INTEGER DEFAULT 1",
        "young_under_25_start_date": "TEXT",
        "young_under_25_end_date": "TEXT",
        "mother_under_30_start_date": "TEXT",
        "mother_under_30_end_date": "TEXT",
        "personal_allowance_start_date": "TEXT",
        "personal_allowance_end_date": "TEXT"
    },

    "partners": {
        "tax_number": "TEXT",
        "email": "TEXT",
        "phone": "TEXT",
        "address": "TEXT",
        "notes": "TEXT"
    },

    "invoices": {
        "partner_id": "INTEGER",
        "invoice_direction": "TEXT DEFAULT 'OUT'",
        "completion_date": "TEXT",
        "due_date": "TEXT",
        "currency": "TEXT DEFAULT 'HUF'",
        "status": "TEXT DEFAULT 'Open'",
        "nav_transaction_id": "TEXT",
        "nav_invoice_operation": "TEXT",
        "source_system": "TEXT DEFAULT 'MANUAL'",
        "imported_at": "TEXT",
        "notes": "TEXT"
    },

    "invoice_payments": {
        "statement_number": "TEXT",
        "statement_date": "TEXT",
        "notes": "TEXT"
    },

    "tax_settings": {
        "minimum_wage": "REAL",
        "guaranteed_wage": "REAL",
        "annual_exempt_limit": "REAL",
        "exempt_limit": "REAL",
        "tb_rate": "REAL",
        "social_rate": "REAL",
        "income_tax_rate": "REAL",
        "income_rate": "REAL",
        "tax_credit_rate": "REAL",
        "tb_minimum_base_multiplier": "REAL",
        "social_minimum_base_multiplier": "REAL",
        "family_allowance_1_child": "REAL",
        "family_allowance_2_children": "REAL",
        "family_allowance_3_children": "REAL",
        "young_under_25_monthly_amount": "REAL",
        "mother_under_30_monthly_amount": "REAL",
        "personal_allowance_monthly_amount": "REAL",
        "created_at": "TEXT",
        "updated_at": "TEXT"
    },

    "app_settings": {
        "ui_font_size": "INTEGER DEFAULT 12"
    },

    "nav_connections": {
        "technical_user": "TEXT",
        "login_name": "TEXT",
        "password": "TEXT",
        "tax_number": "TEXT",
        "signature_key": "TEXT",
        "exchange_key": "TEXT",
        "software_id": "TEXT",
        "test_mode": "INTEGER DEFAULT 0"
    },

    "import_logs": {
        "import_type": "TEXT",
        "import_started": "TEXT",
        "import_finished": "TEXT",
        "imported_count": "INTEGER DEFAULT 0",
        "status": "TEXT",
        "error_message": "TEXT"
    }
}


def get_existing_columns(conn, table_name):

    rows = conn.execute(
        f"PRAGMA table_info({table_name})"
    ).fetchall()

    return {
        row["name"]
        for row in rows
    }


def migrate_columns(conn):

    for table_name, columns in COLUMNS.items():

        existing = get_existing_columns(
            conn,
            table_name
        )

        for column_name, definition in columns.items():

            if column_name not in existing:

                conn.execute(
                    f"""
                    ALTER TABLE {table_name}
                    ADD COLUMN {column_name} {definition}
                    """
                )


def migrate_legacy_data(conn):

    profile_columns = get_existing_columns(
        conn,
        "taxpayer_profiles"
    )

    if "family_allowance_amount" in profile_columns:

        conn.execute(
            """
            UPDATE taxpayer_profiles
            SET
                family_allowance_override =
                    family_allowance_amount,
                family_allowance_mode = 'MANUAL'
            WHERE
                COALESCE(family_allowance_amount, 0) > 0
                AND COALESCE(
                    family_allowance_override, 0
                ) = 0
                AND COALESCE(
                    family_allowance_mode, 'AUTO'
                ) = 'AUTO'
            """
        )

    settings_columns = get_existing_columns(
        conn,
        "tax_settings"
    )

    if (
        "exempt_limit" in settings_columns
        and "annual_exempt_limit" in settings_columns
    ):

        conn.execute(
            """
            UPDATE tax_settings
            SET annual_exempt_limit = exempt_limit
            WHERE annual_exempt_limit IS NULL
              AND exempt_limit IS NOT NULL
            """
        )

    if (
        "income_rate" in settings_columns
        and "income_tax_rate" in settings_columns
    ):

        conn.execute(
            """
            UPDATE tax_settings
            SET income_tax_rate = income_rate
            WHERE income_tax_rate IS NULL
              AND income_rate IS NOT NULL
            """
        )

    if (
        "pension_rate" in settings_columns
        and "health_rate" in settings_columns
        and "tb_rate" in settings_columns
    ):

        conn.execute(
            """
            UPDATE tax_settings
            SET tb_rate =
                COALESCE(pension_rate, 0)
                + COALESCE(health_rate, 0)
            WHERE tb_rate IS NULL
              AND (
                  pension_rate IS NOT NULL
                  OR health_rate IS NOT NULL
              )
            """
        )


def create_indexes(conn):

    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS
        idx_taxpayer_profiles_year
        ON taxpayer_profiles(
            taxpayer_id,
            tax_year
        )
        """
    )

    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS
        idx_partners_taxpayer
        ON partners(taxpayer_id)
        """
    )

    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS
        idx_invoices_taxpayer
        ON invoices(taxpayer_id)
        """
    )

    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS
        idx_invoices_number
        ON invoices(
            taxpayer_id,
            invoice_number
        )
        """
    )

    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS
        idx_invoice_payments_invoice
        ON invoice_payments(invoice_id)
        """
    )

    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS
        idx_invoice_payments_date
        ON invoice_payments(payment_date)
        """
    )

    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS
        idx_import_logs_taxpayer
        ON import_logs(taxpayer_id)
        """
    )


def initialize_app_settings(conn):

    row = conn.execute(
        """
        SELECT id
        FROM app_settings
        LIMIT 1
        """
    ).fetchone()

    if row is None:

        conn.execute(
            """
            INSERT INTO app_settings (
                ui_font_size
            )
            VALUES (12)
            """
        )

def initialize_database():

    conn = get_connection()

    try:
        conn.execute("BEGIN")

        for sql in TABLES.values():
            conn.execute(sql)

        migrate_columns(conn)
        migrate_legacy_data(conn)
        create_indexes(conn)
        initialize_app_settings(conn)

        conn.execute(
            """
            INSERT OR IGNORE INTO schema_migrations (
                version,
                applied_at
            )
            VALUES (?, ?)
            """,
            (
                SCHEMA_VERSION,
                datetime.now().isoformat()
            )
        )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
