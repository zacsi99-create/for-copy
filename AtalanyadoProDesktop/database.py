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
        tax_type TEXT,
        start_date TEXT,
        active INTEGER DEFAULT 1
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

    conn.commit()
    conn.close()
