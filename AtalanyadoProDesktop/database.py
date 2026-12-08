import sqlite3
from pathlib import Path

DB_FILE = Path("atalanyado_pro.db")


def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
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
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS taxpayer_profiles (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        taxpayer_id INTEGER NOT NULL,

        tax_year INTEGER NOT NULL,

        tax_mode TEXT,

        expense_ratio INTEGER,

        vat_mode TEXT,

        main_activity INTEGER DEFAULT 1,

        pensioner INTEGER DEFAULT 0,

        insured_elsewhere INTEGER DEFAULT 0,

        student_full_time INTEGER DEFAULT 0,

        disabled_benefit INTEGER DEFAULT 0,

        young_under_25 INTEGER DEFAULT 0,

        mother_under_30 INTEGER DEFAULT 0,

        children_count INTEGER DEFAULT 0,

        eligible_children_count INTEGER DEFAULT 0,

        family_allowance_mode TEXT DEFAULT 'AUTO',

        family_allowance_override REAL DEFAULT 0,

        active INTEGER DEFAULT 1,

        FOREIGN KEY (taxpayer_id)
        REFERENCES taxpayers(id),

        UNIQUE (
            taxpayer_id,
            tax_year
        )
    )
    """)

    cur.execute("""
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
    """)

    cur.execute("""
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

        nav_transaction_id TEXT,
        nav_invoice_operation TEXT,

        source_system TEXT DEFAULT 'MANUAL',
        imported_at TEXT,

        status TEXT DEFAULT 'Open',

        notes TEXT,

        FOREIGN KEY (taxpayer_id)
            REFERENCES taxpayers(id),

        FOREIGN KEY (partner_id)
            REFERENCES partners(id)
    )
    """)

    cur.execute("""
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
    """)

    cur.execute("""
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
    """)

    cur.execute("""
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
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS tax_settings (

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        tax_year INTEGER UNIQUE,

        minimum_wage REAL,

        guaranteed_wage REAL,

        annual_exempt_limit REAL,

        tb_rate REAL,

        social_rate REAL,

        income_tax_rate REAL,

        tax_credit_rate REAL,

        tb_minimum_base_multiplier REAL,

        social_minimum_base_multiplier REAL,

        family_allowance_1_child REAL,

        family_allowance_2_children REAL,

        family_allowance_3_children REAL,

        young_under_25_monthly_amount REAL,

        mother_under_30_monthly_amount REAL,

        personal_allowance_monthly_amount REAL,

        created_at TEXT
    )
    """)
    
    conn.commit()
    conn.close()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS app_settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        ui_font_size INTEGER DEFAULT 12
    )
    """)
