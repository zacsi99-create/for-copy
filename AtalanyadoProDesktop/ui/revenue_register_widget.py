"""Read-only revenue register and cutoff receivables report."""
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from calendar import monthrange
from html import escape
from pathlib import Path

from PySide6.QtCore import Qt, QDate, QSettings
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QSpinBox, QPushButton,
    QLabel, QTableWidget, QTableWidgetItem, QMessageBox, QTabWidget,
    QFileDialog, QDateEdit,
)
from PySide6.QtGui import QTextDocument
from PySide6.QtPrintSupport import QPrinter
from app_context import get_current_taxpayer_id
from database import get_connection
from revenue_reconciliation import RevenueReconciliation

MONTHS = ('Január', 'Február', 'Március', 'Április', 'Május', 'Június',
          'Július', 'Augusztus', 'Szeptember', 'Október', 'November', 'December')
STATUS = {'OPEN':'Nyitott','PARTIAL':'Részben kiegyenlített',
          'PAID':'Kiegyenlített','OVERPAID':'Túlfizetett','REVIEW':'Ellenőrzendő'}


def display_amount(value):
    try:
        n = Decimal(str(0 if value is None else value))
        if not n.is_finite():
            return 'Hibás összeg'
        return f'{int(n):,}'.replace(',', ' ') if n == n.to_integral_value() else f'{n:,.2f}'.replace(',', ' ')
    except (ValueError, TypeError, InvalidOperation):
        return 'Hibás összeg'


def excel_number(value):
    n = Decimal(str(value))
    if not n.is_finite():
        raise ValueError('Érvénytelen összeg az exportban.')
    return int(n) if n == n.to_integral_value() else float(n)


class RevenueRegisterWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.loaded_taxpayer_id = None
        self.year_spin = QSpinBox()
        self.year_spin.setRange(2020, 2100)
        self.year_spin.setValue(date.today().year)
        self.year_spin.setMaximumWidth(100)
        self.period_combo = QComboBox()
        self.period_combo.addItems(['Tárgyév', 'Havi', 'Negyedéves', 'Egyedi'])
        self.month_combo = QComboBox()
        self.month_combo.addItems(MONTHS)
        self.quarter_combo = QComboBox()
        self.quarter_combo.addItems(['I. negyedév', 'II. negyedév', 'III. negyedév', 'IV. negyedév'])
        self.from_date = QDateEdit()
        self.to_date = QDateEdit()
        for widget in (self.from_date, self.to_date):
            widget.setCalendarPopup(True)
            widget.setDisplayFormat('yyyy.MM.dd.')
            widget.setMaximumWidth(140)
        self.from_date.setDate(QDate(date.today().year, 1, 1))
        self.to_date.setDate(QDate.currentDate())
        self.refresh_button = QPushButton('Frissítés')
        self.export_button = QPushButton('Bevétel Excel')
        self.receivables_excel_button = QPushButton('Kintlévőség Excel')
        self.receivables_pdf_button = QPushButton('Kintlévőség PDF')
        self.taxpayer_label = QLabel('Aktív vállalkozó: nincs kiválasztva')
        self.summary_label = QLabel('Nincs betöltött adat.')
        self.receivables_label = QLabel('Kintlévőség: nincs betöltött adat.')
        self.warning_label = QLabel('Egyeztetési kimutatás, nem hitelesített adóbevallási vagy könyvelési adat. Devizás és módosító tételek külön ellenőrzendők.')
        self.warning_label.setWordWrap(True)
        self.month_table = self._table(('Hónap', 'Beérkezett bevétel (Ft)'))
        self.invoice_table = self._table(('Számla ID','Számlaszám','Partner','Pénznem','Számla összege','Kiegyenlítve','Hátralék','Állapot'))
        self.payment_table = self._table(('Számlaszám','Beérkezés dátuma','Összeg','Kivonatszám','Kivonat dátuma'))
        self.review_table = self._table(('Számlaszám','Ellenőrzési probléma'))
        self.receivables_table = self._table(('Partner','Adószám','Számlaszám','Számla kelte','Határidő','Pénznem','Bruttó','Fizetve','Kintlévőség','Késedelmes nap','Lejárt összeg','Ellenőrzés'))
        controls = QHBoxLayout()
        for label, widget in (('Adóév:',self.year_spin),('Időszak:',self.period_combo),
                              ('Hónap:',self.month_combo),('Negyedév:',self.quarter_combo),
                              ('Kezdete:',self.from_date),('Vége:',self.to_date)):
            controls.addWidget(QLabel(label))
            controls.addWidget(widget)
        controls.addWidget(self.refresh_button)
        controls.addStretch()
        exports = QHBoxLayout()
        for widget in (self.export_button, self.receivables_excel_button, self.receivables_pdf_button):
            exports.addWidget(widget)
        exports.addStretch()
        self.tabs = QTabWidget()
        for table, title in ((self.month_table,'Havi bevételek'),(self.invoice_table,'Számlaegyenlegek'),
                             (self.payment_table,'Kiegyenlítések'),(self.review_table,'Ellenőrzendő'),
                             (self.receivables_table,'Kintlévőség-analitika')):
            self.tabs.addTab(table,title)
        layout = QVBoxLayout(self)
        layout.addWidget(self.taxpayer_label)
        layout.addLayout(controls)
        layout.addLayout(exports)
        layout.addWidget(self.summary_label)
        layout.addWidget(self.receivables_label)
        layout.addWidget(self.warning_label)
        layout.addWidget(self.tabs)
        self.period_combo.currentIndexChanged.connect(self._period_visibility)
        self.year_spin.valueChanged.connect(self.refresh_data)
        self.month_combo.currentIndexChanged.connect(self.refresh_data)
        self.quarter_combo.currentIndexChanged.connect(self.refresh_data)
        self.from_date.dateChanged.connect(self.refresh_data)
        self.to_date.dateChanged.connect(self.refresh_data)
        self.refresh_button.clicked.connect(self.refresh_data)
        self.export_button.clicked.connect(self.export_excel)
        self.receivables_excel_button.clicked.connect(self.export_receivables_excel)
        self.receivables_pdf_button.clicked.connect(self.export_receivables_pdf)
        self._period_visibility()
        self.refresh_data()

    @staticmethod
    def _table(headers):
        table = QTableWidget()
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(True)
        return table

    @staticmethod
    def _fill(table, rows, numeric_columns=()):
        table.setSortingEnabled(False)
        table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                item = QTableWidgetItem(str(value if value is not None else ''))
                if j in numeric_columns:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                table.setItem(i,j,item)
        table.setSortingEnabled(True)

    def _period_visibility(self, *_):
        mode = self.period_combo.currentText()
        self.month_combo.setVisible(mode == 'Havi')
        self.quarter_combo.setVisible(mode == 'Negyedéves')
        self.from_date.setVisible(mode == 'Egyedi')
        self.to_date.setVisible(mode == 'Egyedi')
        self.refresh_data()

    def _period(self):
        year = self.year_spin.value()
        mode = self.period_combo.currentText()
        if mode == 'Havi':
            month = self.month_combo.currentIndex() + 1
            return date(year,month,1),date(year,month,monthrange(year,month)[1])
        if mode == 'Negyedéves':
            first = self.quarter_combo.currentIndex() * 3 + 1
            last = first + 2
            return date(year,first,1),date(year,last,monthrange(year,last)[1])
        if mode == 'Egyedi':
            start = self.from_date.date().toPython()
            end = self.to_date.date().toPython()
            if start > end:
                raise ValueError('Az időszak kezdete nem lehet későbbi a végénél.')
            return start,end
        return date(year,1,1),date(year,12,31)

    def _taxpayer_name(self, taxpayer_id):
        conn = get_connection()
        try:
            row = conn.execute('SELECT name FROM taxpayers WHERE id=?',(taxpayer_id,)).fetchone()
            return row['name'] if row else 'Ismeretlen vállalkozó'
        finally:
            conn.close()

    def _load_payment_rows(self,taxpayer_id,year):
        conn = get_connection()
        try:
            rows = conn.execute('''SELECT i.invoice_number,p.payment_date,p.amount,p.statement_number,p.statement_date
                FROM invoice_payments p JOIN invoices i ON i.id=p.invoice_id
                WHERE i.taxpayer_id=? AND p.payment_date>=? AND p.payment_date<?
                ORDER BY p.payment_date,p.id''',(taxpayer_id,f'{year}-01-01',f'{year+1}-01-01')).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def _clear(self):
        for table in (self.month_table,self.invoice_table,self.payment_table,self.review_table,self.receivables_table):
            table.setRowCount(0)
        self.summary_label.setText('Nincs betöltött adat.')
        self.receivables_label.setText('Kintlévőség: nincs betöltött adat.')

    def _receivables(self):
        taxpayer_id = get_current_taxpayer_id()
        if taxpayer_id is None:
            raise ValueError('Nincs aktív vállalkozó.')
        start,end = self._period()
        snapshot = RevenueReconciliation(taxpayer_id,self.year_spin.value()).get_receivables_as_of(end)
        # A fordulónapi kintlévőség állományi adat: az időszak kezdete nem szűri ki a régebbi nyitott számlákat.
        return start,end,snapshot

    def refresh_data(self,*_):
        self._clear()
        taxpayer_id = get_current_taxpayer_id()
        if taxpayer_id is None:
            self.taxpayer_label.setText('Aktív vállalkozó: nincs kiválasztva')
            return
        year = self.year_spin.value()
        try:
            name = self._taxpayer_name(taxpayer_id)
            summary = RevenueReconciliation(taxpayer_id,year).reconcile()
            payments = self._load_payment_rows(taxpayer_id,year)
            start,end,receivables = self._receivables()
            self.taxpayer_label.setText(f'Aktív vállalkozó: {name} | Adóév: {year}')
            self.summary_label.setText(f'Beérkezett éves összeg: {display_amount(summary["annual_revenue"])} Ft | Számlák: {summary["total_invoices"]} | Nyitott: {summary["open_invoices"]} | Részben fizetett: {summary["partial_invoices"]} | Ellenőrzendő: {summary["review_invoices"]}')
            self.receivables_label.setText(f'Fordulónap: {end.isoformat()} | Kintlévőség HUF: {display_amount(receivables["total_outstanding_huf"])} Ft | Lejárt: {display_amount(receivables["total_overdue_huf"])} Ft | Ellenőrzendő: {receivables["review_count"]}')
            self._fill(self.month_table,[(MONTHS[m-1],display_amount(summary['monthly_revenues'].get(m,0))) for m in range(1,13)],(1,))
            self._fill(self.invoice_table,[(r['invoice_id'],r['invoice_number'],r['partner_name'],r['currency'],display_amount(r['gross_amount']),display_amount(r['paid_amount']),display_amount(r['remaining_amount']),STATUS.get(r['status'],r['status'])) for r in summary['results']],(4,5,6))
            self._fill(self.payment_table,[(r['invoice_number'],r['payment_date'],display_amount(r['amount']),r['statement_number'] or '',r['statement_date'] or '') for r in payments],(2,))
            self._fill(self.review_table,[(r['invoice_number'],issue) for r in summary['results'] for issue in r['issues']])
            self._fill(self.receivables_table,[(r['partner_name'],r['partner_tax_number'],r['invoice_number'],r['invoice_date'],r['due_date'] or '',r['currency'],display_amount(r['gross_amount']),display_amount(r['paid_as_of']),display_amount(r['outstanding_as_of']),r['days_overdue'],display_amount(r['overdue_amount']),'; '.join(r['issues'])) for r in receivables['rows']],(6,7,8,9,10))
            self.loaded_taxpayer_id = taxpayer_id
        except Exception as exc:
            self._clear()
            QMessageBox.critical(self,'Bevételi nyilvántartás hiba',str(exc))

    @staticmethod
    def _format_sheet(sheet,header_row,number_columns):
        from openpyxl.styles import Font,PatternFill
        from openpyxl.utils import get_column_letter
        for cell in sheet[header_row]:
            cell.font = Font(bold=True,color='FFFFFF')
            cell.fill = PatternFill('solid',fgColor='17365D')
        for row in sheet.iter_rows(min_row=header_row+1):
            for col in number_columns:
                row[col-1].number_format = '#,##0.00'
        sheet.freeze_panes = f'A{header_row+1}'
        sheet.auto_filter.ref = f'A{header_row}:{get_column_letter(sheet.max_column)}{sheet.max_row}'
        for col in range(1,sheet.max_column+1):
            sheet.column_dimensions[get_column_letter(col)].width=26

    _excel_number = staticmethod(excel_number)

    def export_excel(self):
        taxpayer_id = get_current_taxpayer_id()
        if taxpayer_id is None:
            QMessageBox.warning(self,'Excel export','Nincs aktív vállalkozó.')
            return
        year = self.year_spin.value()
        filename,_ = QFileDialog.getSaveFileName(self,'Bevételi nyilvántartás mentése',f'beveteli_nyilvantartas_{taxpayer_id}_{year}.xlsx','Excel (*.xlsx)')
        if not filename:
            return
        if not filename.lower().endswith('.xlsx'):
            filename += '.xlsx'
        try:
            from openpyxl import Workbook
            result = RevenueReconciliation(taxpayer_id,year).reconcile()
            payments = self._load_payment_rows(taxpayer_id,year)
            book = Workbook()
            sheet = book.active
            sheet.title = 'Havi bevételek'
            sheet.append(['Vállalkozó',self._taxpayer_name(taxpayer_id)])
            sheet.append(['Adóév',year])
            sheet.append(['Hónap','Beérkezett összeg (Ft)'])
            for m in range(1,13):
                sheet.append([MONTHS[m-1],excel_number(result['monthly_revenues'].get(m,0))])
            sheet.append(['Összesen',excel_number(result['annual_revenue'])])
            self._format_sheet(sheet,3,(2,))
            invoices = book.create_sheet('Számlák')
            invoices.append(['Számlaszám','Partner','Pénznem','Bruttó összeg','Kiegyenlítve','Hátralék','Állapot'])
            for r in result['results']:
                invoices.append([r['invoice_number'],r['partner_name'],r['currency'],excel_number(r['gross_amount']),excel_number(r['paid_amount']),excel_number(r['remaining_amount']),STATUS.get(r['status'],r['status'])])
            self._format_sheet(invoices,1,(4,5,6))
            paid = book.create_sheet('Kiegyenlítések')
            paid.append(['Számlaszám','Beérkezés dátuma','Összeg (Ft)','Kivonatszám','Kivonat dátuma'])
            for r in payments:
                paid.append([r['invoice_number'],r['payment_date'],excel_number(r['amount']),r['statement_number'] or '',r['statement_date'] or ''])
            self._format_sheet(paid,1,(3,))
            review = book.create_sheet('Ellenőrzendő')
            review.append(['Számlaszám','Probléma'])
            for r in result['results']:
                for issue in r['issues']:
                    review.append([r['invoice_number'],issue])
            self._format_sheet(review,1,())
            book.save(filename)
            QMessageBox.information(self,'Excel export',f'Elmentve: {filename}')
        except Exception as exc:
            QMessageBox.critical(self,'Excel export hiba',str(exc))

    def export_receivables_excel(self):
        try:
            from openpyxl import Workbook
            start,end,snapshot = self._receivables()
            taxpayer_id = get_current_taxpayer_id()
            filename,_ = QFileDialog.getSaveFileName(self,'Kintlévőség Excel',f'kintlevoseg_{taxpayer_id}_{end.isoformat()}.xlsx','Excel (*.xlsx)')
            if not filename:
                return
            if not filename.lower().endswith('.xlsx'):
                filename += '.xlsx'
            book = Workbook()
            sheet = book.active
            sheet.title = 'Kintlévőség'
            sheet.append(['Vállalkozó',self._taxpayer_name(taxpayer_id)])
            sheet.append(['Fordulónap',end.isoformat()])
            sheet.append(['Megjegyzés','Állományi kimutatás: az időszak előtt kiállított, nyitott számlákat is tartalmazza.'])
            sheet.append(['Partner','Adószám','Számlaszám','Számla kelte','Határidő','Pénznem','Bruttó','Kiegyenlítve','Kintlévőség','Késedelmes nap','Lejárt összeg','Ellenőrzés'])
            for r in snapshot['rows']:
                sheet.append([r['partner_name'],r['partner_tax_number'],r['invoice_number'],r['invoice_date'],r['due_date'] or '',r['currency'],excel_number(r['gross_amount']),excel_number(r['paid_as_of']),excel_number(r['outstanding_as_of']),r['days_overdue'],excel_number(r['overdue_amount']),'; '.join(r['issues'])])
            self._format_sheet(sheet,4,(7,8,9,10,11))
            totals = book.create_sheet('Összesítés')
            totals.append(['Fordulónap',end.isoformat()])
            totals.append(['Kintlévőség HUF',excel_number(snapshot['total_outstanding_huf'])])
            totals.append(['Lejárt HUF',excel_number(snapshot['total_overdue_huf'])])
            totals.append(['Ellenőrzendő tételek',snapshot['review_count']])
            book.save(filename)
            QMessageBox.information(self,'Kintlévőség Excel',f'Elmentve: {filename}')
        except Exception as exc:
            QMessageBox.critical(self,'Kintlévőség Excel hiba',str(exc))

    def export_receivables_pdf(self):
        try:
            start,end,snapshot = self._receivables()
            taxpayer_id = get_current_taxpayer_id()
            filename,_ = QFileDialog.getSaveFileName(self,'Kintlévőség PDF',f'kintlevoseg_{taxpayer_id}_{end.isoformat()}.pdf','PDF (*.pdf)')
            if not filename:
                return
            if not filename.lower().endswith('.pdf'):
                filename += '.pdf'
            rows = []
            for r in snapshot['rows']:
                values = [r['partner_name'],r['invoice_number'],r['due_date'] or '',r['currency'],display_amount(r['gross_amount']),display_amount(r['paid_as_of']),display_amount(r['outstanding_as_of']),str(r['days_overdue']),'; '.join(r['issues'])]
                rows.append('<tr>'+''.join(f'<td>{escape(str(v))}</td>' for v in values)+'</tr>')
            headers = ['Partner','Számla','Határidő','Deviza','Bruttó','Fizetve','Kintlévőség','Késedelmes nap','Ellenőrzés']
            html = '<html><body><h2>Kintlévőség-analitika</h2>'
            html += f'<p>Vállalkozó: {escape(self._taxpayer_name(taxpayer_id))}<br>Fordulónap: {end.isoformat()}</p>'
            html += f'<p>Kintlévőség HUF: {display_amount(snapshot["total_outstanding_huf"])} Ft | Lejárt HUF: {display_amount(snapshot["total_overdue_huf"])} Ft</p>'
            html += '<p>Állományi egyeztetési kimutatás. Devizás és módosító tételek külön ellenőrzendők.</p>'
            html += '<table border="1" cellspacing="0" cellpadding="3"><tr>'+''.join(f'<th>{escape(h)}</th>' for h in headers)+'</tr>'+''.join(rows)+'</table></body></html>'
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            printer.setOutputFileName(filename)
            document = QTextDocument()
            document.setHtml(html)
            document.print_(printer)
            QMessageBox.information(self,'Kintlévőség PDF',f'Elmentve: {filename}')
        except Exception as exc:
            QMessageBox.critical(self,'Kintlévőség PDF hiba',str(exc))
