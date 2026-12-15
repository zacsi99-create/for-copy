"""NAV import SQLite integration tests, using an isolated temporary database.
Run: python test_nav_import_service.py
No NAV network requests and no production database writes.
"""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from nav_import_service import InvoiceImportService, InvoiceImportError


class TestNAVImportService(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'test.db'
        self.create_schema()
        self.patcher = patch('nav_import_service.get_connection', side_effect=self.connection)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.service = InvoiceImportService()

    def connection(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys=ON')
        return conn

    def create_schema(self):
        conn = self.connection()
        try:
            conn.executescript('''
                CREATE TABLE taxpayers(id INTEGER PRIMARY KEY, name TEXT);
                CREATE TABLE partners(
                    id INTEGER PRIMARY KEY, taxpayer_id INTEGER NOT NULL,
                    name TEXT NOT NULL, tax_number TEXT
                );
                CREATE TABLE invoices(
                    id INTEGER PRIMARY KEY, taxpayer_id INTEGER NOT NULL,
                    partner_id INTEGER, invoice_number TEXT NOT NULL,
                    invoice_direction TEXT, invoice_date TEXT NOT NULL,
                    completion_date TEXT, due_date TEXT, gross_amount REAL NOT NULL,
                    currency TEXT, status TEXT, nav_transaction_id TEXT,
                    nav_invoice_operation TEXT, source_system TEXT,
                    imported_at TEXT, notes TEXT
                );
                CREATE TABLE invoice_payments(
                    id INTEGER PRIMARY KEY, invoice_id INTEGER NOT NULL,
                    payment_date TEXT, amount REAL, statement_number TEXT
                );
                INSERT INTO taxpayers VALUES(1, 'Első EV');
                INSERT INTO taxpayers VALUES(2, 'Második EV');
            ''')
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def invoice(**overrides):
        data = dict(
            taxpayer_id=1, invoice_number='T-001', invoice_date='2026-12-01',
            completion_date='2026-12-01', gross_amount=125000,
            partner_name='Teszt Kft.', partner_tax_number='12345678-2-42',
            nav_transaction_id='TX-001', currency='HUF',
            invoice_operation='CREATE', due_date='2026-12-15',
        )
        data.update(overrides)
        return data

    def query(self, sql, args=()):
        conn = self.connection()
        try:
            return conn.execute(sql, args).fetchall()
        finally:
            conn.close()

    def test_import_creates_partner_and_invoice(self):
        self.assertTrue(self.service.import_invoice(**self.invoice()))
        partner = self.query('SELECT * FROM partners')[0]
        saved = self.query('SELECT * FROM invoices')[0]
        self.assertEqual(partner['tax_number'], '12345678242')
        self.assertEqual(saved['partner_id'], partner['id'])
        self.assertEqual(saved['gross_amount'], 125000)
        self.assertEqual(saved['source_system'], 'NAV')
        self.assertEqual(saved['status'], 'Open')

    def test_repeat_is_idempotent(self):
        self.assertTrue(self.service.import_invoice(**self.invoice()))
        self.assertFalse(self.service.import_invoice(**self.invoice()))
        self.assertEqual(len(self.query('SELECT * FROM invoices')), 1)
        self.assertEqual(len(self.query('SELECT * FROM partners')), 1)

    def test_existing_manual_invoice_is_not_overwritten(self):
        conn = self.connection()
        try:
            conn.execute("INSERT INTO invoices(taxpayer_id,invoice_number,invoice_date,gross_amount,source_system) VALUES(1,'T-001','2026-12-01',50000,'MANUAL')")
            conn.commit()
        finally:
            conn.close()
        with self.assertRaises(InvoiceImportError):
            self.service.import_invoice(**self.invoice())
        self.assertEqual(self.query('SELECT gross_amount FROM invoices')[0][0], 50000)
        self.assertEqual(len(self.query('SELECT * FROM partners')), 0)

    def test_partner_reused_by_tax_number(self):
        self.service.import_invoice(**self.invoice())
        self.service.import_invoice(**self.invoice(
            invoice_number='T-002', nav_transaction_id='TX-002',
            partner_name='Teszt Kft. új név'))
        self.assertEqual(len(self.query('SELECT * FROM partners')), 1)
        self.assertEqual(len(self.query('SELECT * FROM invoices')), 2)

    def test_taxpayers_are_isolated(self):
        self.service.import_invoice(**self.invoice())
        self.service.import_invoice(**self.invoice(taxpayer_id=2, nav_transaction_id='TX-002'))
        self.assertEqual(len(self.query('SELECT * FROM partners')), 2)
        self.assertEqual(len(self.query('SELECT * FROM invoices')), 2)

    def test_modify_and_storno_rejected(self):
        for operation in ('MODIFY', 'STORNO'):
            with self.subTest(operation=operation):
                with self.assertRaises(InvoiceImportError):
                    self.service.import_invoice(**self.invoice(invoice_operation=operation))
        self.assertEqual(len(self.query('SELECT * FROM invoices')), 0)

    def test_foreign_currency_rejected(self):
        with self.assertRaises(InvoiceImportError):
            self.service.import_invoice(**self.invoice(currency='EUR'))

    def test_missing_transaction_rejected(self):
        with self.assertRaises(InvoiceImportError):
            self.service.import_invoice(**self.invoice(nav_transaction_id=''))

    def test_invalid_amount_rejected(self):
        for amount in ('NaN', '-100', '125.50'):
            with self.subTest(amount=amount):
                with self.assertRaises(InvoiceImportError):
                    self.service.import_invoice(**self.invoice(gross_amount=amount))

    def test_batch_reports_errors_without_losing_success(self):
        first = self.invoice()
        second = self.invoice(invoice_number='T-002', nav_transaction_id='TX-002', currency='EUR')
        result = self.service.import_invoices(1, [
            {k: v for k, v in first.items() if k != 'taxpayer_id'},
            {k: v for k, v in second.items() if k != 'taxpayer_id'},
        ])
        self.assertEqual(result['imported_count'], 1)
        self.assertEqual(result['error_count'], 1)
        self.assertFalse(result['success'])
        self.assertEqual(len(self.query('SELECT * FROM invoices')), 1)

    def test_existing_payment_unchanged(self):
        self.service.import_invoice(**self.invoice())
        conn = self.connection()
        try:
            invoice_id = conn.execute('SELECT id FROM invoices').fetchone()[0]
            conn.execute('INSERT INTO invoice_payments(invoice_id,payment_date,amount,statement_number) VALUES(?,?,?,?)', (invoice_id, '2026-12-10', 25000, 'K-01'))
            conn.commit()
        finally:
            conn.close()
        self.assertFalse(self.service.import_invoice(**self.invoice()))
        self.assertEqual(self.query('SELECT amount FROM invoice_payments')[0][0], 25000)


if __name__ == '__main__':
    unittest.main(verbosity=2)
