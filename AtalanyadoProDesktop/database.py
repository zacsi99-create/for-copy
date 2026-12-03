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

    # =====================================================
    # VÁLLALKOZÓK
    # =====================================================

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

    # =====================================================
    # ÉVES ADÓZÓI PROFIL
    # =====================================================

    cur.execute("""
    CREATE TABLE IF NOT EXISTS taxpayer_profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        taxpayer_id INTEGER NOT NULL,

        tax_year INTEGER NOT NULL,

        tax_mode TEXT,

        expense_ratio INTEGER,

        vat_mode TEXT,

        pensioner INTEGER DEFAULT 0,

        insured_elsewhere INTEGER DEFAULT 0,

        disabled_benefit INTEGER DEFAULT 0,

        young_under_25 INTEGER DEFAULT 0,

        mother_under_30 INTEGER DEFAULT 0,

        personal_allowance INTEGER DEFAULT 0,

        monthly_tax_relief REAL DEFAULT 0,

        active INTEGER DEFAULT 1,

        FOREIGN KEY (taxpayer_id)
        REFERENCES taxpayers(id),

        UNIQUE (
            taxpayer_id,
            tax_year
        )
    )
    """)

    # =====================================================
    # PARTNEREK
    # =====================================================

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

    # =====================================================
    # SZÁMLÁK
 
