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

        tax_number TEXT,
        name TEXT NOT NULL,

        start_date TEXT,

        active INTEGER DEFAULT 1,

        activity_name TEXT,
        activity_code TEXT,

        tax_mode TEXT,

        expense_ratio INTEGER,

        vat_mode TEXT,

        pensioner INTEGER DEFAULT 0,
        insured_elsewhere INTEGER DEFAULT 0,

        suspended INTEGER DEFAULT 0,
        suspended_from TEXT,
        suspended_to TEXT,

        notes TEXT
    )
    """)
    
        cur.execute("""
    CREATE TABLE IF NOT EXISTS invoices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        taxpayer_id INTEGER NOT NULL,

        invoice_number TEXT NOT NULL,

        invoice_date TEXT,
        due_date TEXT,

        partner_name TEXT,

        gross_amount REAL,

        currency TEXT,

        status TEXT,

        notes TEXT,

        FOREIGN KEY (taxpayer_id)
        REFERENCES taxpayers(id)
    )
    """)
    
        cur.execute("""
    CREATE TABLE IF NOT EXISTS invoice_payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        invoice_id INTEGER NOT NULL,

        taxpayer_id INTEGER NOT NULL,

        payment_date TEXT NOT NULL,

        statement_number TEXT,

        amount REAL NOT NULL,

        payment_method TEXT,

        notes TEXT,

        FOREIGN KEY (invoice_id)
        REFERENCES invoices(id),

        FOREIGN KEY (taxpayer_id)
        REFERENCES taxpayers(id)
    )
    """)
    
    cur.execute("""
    CREATE TABLE IF NOT EXISTS tax_settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        tax_year INTEGER NOT NULL UNIQUE,

        exempt_limit REAL,

        pension_rate REAL,
        health_rate REAL,
        social_rate REAL,
        income_rate REAL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS monthly_revenues (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        taxpayer_id INTEGER NOT NULL,

        tax_year INTEGER NOT NULL,
        tax_month INTEGER NOT NULL,

        revenue REAL DEFAULT 0,

        FOREIGN KEY (taxpayer_id)
        REFERENCES taxpayers(id)
    )
    """)
    
    CREATE TABLE IF NOT EXISTS monthly_revenues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    taxpayer_id INTEGER NOT NULL,

    tax_year INTEGER NOT NULL,
    tax_month INTEGER NOT NULL,

    revenue REAL DEFAULT 0,

    FOREIGN KEY (taxpayer_id)
    REFERENCES taxpayers(id)
    )
    
    conn.commit()
    conn.close()
