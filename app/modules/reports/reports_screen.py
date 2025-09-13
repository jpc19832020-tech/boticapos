from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QPushButton,
    QFileDialog,
    QDateEdit,
    QSpinBox,
)
from PySide6.QtCore import QDate
from PySide6.QtGui import QTextDocument
from PySide6.QtPrintSupport import QPrinter

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.db.models import SessionLocal, Sale, SaleItem, Product, Batch
from app.db.repositories import ProductRepository


class ReportsScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.db: Session = SessionLocal()
        self.repo = ProductRepository(self.db)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        tabs = QTabWidget()
        layout.addWidget(tabs)

        # Ventas por día/usuario
        sales_tab = QWidget()
        sv = QVBoxLayout(sales_tab)
        controls = QHBoxLayout()
        controls.addWidget(QLabel("Desde:"))
        self.from_date = QDateEdit()
        self.from_date.setCalendarPopup(True)
        self.from_date.setDate(QDate.currentDate().addDays(-7))
        controls.addWidget(self.from_date)
        controls.addWidget(QLabel("Hasta:"))
        self.to_date = QDateEdit()
        self.to_date.setCalendarPopup(True)
        self.to_date.setDate(QDate.currentDate())
        controls.addWidget(self.to_date)
        refresh_btn = QPushButton("Actualizar")
        refresh_btn.clicked.connect(self.load_sales_reports)
        controls.addWidget(refresh_btn)
        export_csv_btn = QPushButton("Exportar CSV")
        export_csv_btn.clicked.connect(self.export_sales_csv)
        controls.addWidget(export_csv_btn)
        export_pdf_btn = QPushButton("Exportar PDF")
        export_pdf_btn.clicked.connect(self.export_sales_pdf)
        controls.addWidget(export_pdf_btn)
        sv.addLayout(controls)

        self.sales_by_day = QTableWidget()
        self.sales_by_day.setColumnCount(2)
        self.sales_by_day.setHorizontalHeaderLabels(["Fecha", "Monto Total"])
        self.sales_by_day.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        sv.addWidget(QLabel("Ventas por Día"))
        sv.addWidget(self.sales_by_day)

        self.sales_by_user = QTableWidget()
        self.sales_by_user.setColumnCount(2)
        self.sales_by_user.setHorizontalHeaderLabels(["Usuario", "Monto Total"])
        self.sales_by_user.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        sv.addWidget(QLabel("Ventas por Usuario"))
        sv.addWidget(self.sales_by_user)
        tabs.addTab(sales_tab, "Ventas")

        # Top productos
        top_tab = QWidget()
        tv = QVBoxLayout(top_tab)
        top_controls = QHBoxLayout()
        top_controls.addWidget(QLabel("Top N:"))
        self.top_n = QSpinBox()
        self.top_n.setRange(1, 1000)
        self.top_n.setValue(10)
        top_controls.addWidget(self.top_n)
        top_refresh = QPushButton("Actualizar")
        top_refresh.clicked.connect(self.load_top_products)
        top_controls.addWidget(top_refresh)
        top_export_csv = QPushButton("Exportar CSV")
        top_export_csv.clicked.connect(self.export_top_csv)
        top_controls.addWidget(top_export_csv)
        top_export_pdf = QPushButton("Exportar PDF")
        top_export_pdf.clicked.connect(self.export_top_pdf)
        top_controls.addWidget(top_export_pdf)
        tv.addLayout(top_controls)

        self.top_products = QTableWidget()
        self.top_products.setColumnCount(3)
        self.top_products.setHorizontalHeaderLabels(["Producto", "Cantidad", "Importe"])
        self.top_products.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        tv.addWidget(self.top_products)
        tabs.addTab(top_tab, "Top Productos")

        # Inventario: quiebres y vencimientos
        inv_tab = QWidget()
        iv = QVBoxLayout(inv_tab)
        inv_controls = QHBoxLayout()
        inv_controls.addWidget(QLabel("Vence en ≤ (días):"))
        self.days_thresh = QSpinBox()
        self.days_thresh.setRange(1, 365)
        self.days_thresh.setValue(30)
        inv_controls.addWidget(self.days_thresh)
        inv_refresh = QPushButton("Actualizar")
        inv_refresh.clicked.connect(self.load_inventory_alerts)
        inv_controls.addWidget(inv_refresh)
        iv.addLayout(inv_controls)

        self.low_stock = QTableWidget()
        self.low_stock.setColumnCount(3)
        self.low_stock.setHorizontalHeaderLabels(["Producto", "Stock", "Stock Mínimo"])
        self.low_stock.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        iv.addWidget(QLabel("Quiebres de Stock"))
        iv.addWidget(self.low_stock)

        self.expiring = QTableWidget()
        self.expiring.setColumnCount(3)
        self.expiring.setHorizontalHeaderLabels(["Producto", "Lote", "Vence"])
        self.expiring.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        iv.addWidget(QLabel("Vencimientos Próximos"))
        iv.addWidget(self.expiring)
        tabs.addTab(inv_tab, "Inventario")

        # initial load
        self.load_sales_reports()
        self.load_top_products()
        self.load_inventory_alerts()

    def _dates(self):
        d1 = self.from_date.date().toPython()
        d2 = self.to_date.date().toPython()
        return d1, d2

    def load_sales_reports(self):
        d1, d2 = self._dates()
        # by day
        q1 = (
            self.db.query(func.date(Sale.sale_date), func.coalesce(func.sum(Sale.final_amount), 0.0))
            .filter(Sale.sale_date >= d1, Sale.sale_date <= d2)
            .group_by(func.date(Sale.sale_date))
            .order_by(func.date(Sale.sale_date))
            .all()
        )
        self.sales_by_day.setRowCount(len(q1))
        for r, (day, total) in enumerate(q1):
            self.sales_by_day.setItem(r, 0, QTableWidgetItem(str(day)))
            self.sales_by_day.setItem(r, 1, QTableWidgetItem(f"{float(total):.2f}"))

        # by user
        from app.db.models import User
        q2 = (
            self.db.query(User.username, func.coalesce(func.sum(Sale.final_amount), 0.0))
            .join(User, User.id == Sale.user_id)
            .filter(Sale.sale_date >= d1, Sale.sale_date <= d2)
            .group_by(User.username)
            .order_by(User.username)
            .all()
        )
        self.sales_by_user.setRowCount(len(q2))
        for r, (user, total) in enumerate(q2):
            self.sales_by_user.setItem(r, 0, QTableWidgetItem(user))
            self.sales_by_user.setItem(r, 1, QTableWidgetItem(f"{float(total):.2f}"))

    def load_top_products(self):
        n = int(self.top_n.value())
        q = (
            self.db.query(Product.name, func.coalesce(func.sum(SaleItem.quantity), 0), func.coalesce(func.sum(SaleItem.subtotal), 0.0))
            .join(Product, Product.id == SaleItem.product_id)
            .group_by(Product.name)
            .order_by(func.sum(SaleItem.quantity).desc())
            .limit(n)
            .all()
        )
        self.top_products.setRowCount(len(q))
        for r, (name, qty, amt) in enumerate(q):
            self.top_products.setItem(r, 0, QTableWidgetItem(name))
            self.top_products.setItem(r, 1, QTableWidgetItem(str(int(qty))))
            self.top_products.setItem(r, 2, QTableWidgetItem(f"{float(amt):.2f}"))

    def load_inventory_alerts(self):
        # low stock
        low = self.repo.get_low_stock_products()
        self.low_stock.setRowCount(len(low))
        for r, p in enumerate(low):
            total_stock = sum(b.stock for b in p.batches)
            self.low_stock.setItem(r, 0, QTableWidgetItem(p.name))
            self.low_stock.setItem(r, 1, QTableWidgetItem(str(total_stock)))
            self.low_stock.setItem(r, 2, QTableWidgetItem(str(p.minimum_stock)))

        # expiring
        days = int(self.days_thresh.value())
        exp = self.repo.get_expiring_batches(days)
        self.expiring.setRowCount(len(exp))
        for r, b in enumerate(exp):
            self.expiring.setItem(r, 0, QTableWidgetItem(b.product.name))
            self.expiring.setItem(r, 1, QTableWidgetItem(b.batch_number))
            self.expiring.setItem(r, 2, QTableWidgetItem(b.expiration_date.strftime("%Y-%m-%d")))

    def export_sales_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Guardar CSV Ventas", "ventas.csv", "CSV Files (*.csv)")
        if not path:
            return
        import csv
        d1, d2 = self._dates()
        rows = [("Fecha", "Monto Total")]
        for r in range(self.sales_by_day.rowCount()):
            rows.append((self.sales_by_day.item(r, 0).text(), self.sales_by_day.item(r, 1).text()))
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerows(rows)

    def export_top_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Guardar CSV Top", "top_productos.csv", "CSV Files (*.csv)")
        if not path:
            return
        import csv
        rows = [("Producto", "Cantidad", "Importe")]
        for r in range(self.top_products.rowCount()):
            rows.append(
                (
                    self.top_products.item(r, 0).text(),
                    self.top_products.item(r, 1).text(),
                    self.top_products.item(r, 2).text(),
                )
            )
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerows(rows)

    # Helpers PDF
    def _table_to_html(self, title: str, headers: list[str], rows: list[list[str]]) -> str:
        head_html = ''.join(f'<th style="text-align:left;padding:4px;">{h}</th>' for h in headers)
        body_html = ''
        for r in rows:
            tds = ''.join(f'<td style="padding:4px;">{c}</td>' for c in r)
            body_html += f'<tr>{tds}</tr>'
        return f"""
        <html>
          <head>
            <meta charset='utf-8'>
            <style>
              body {{ font-family: Arial, sans-serif; font-size: 11pt; }}
              h2 {{ margin: 0 0 8px 0; }}
              table {{ border-collapse: collapse; width: 100%; }}
              th {{ background: #eee; }}
              td, th {{ border: 1px solid #ccc; }}
            </style>
          </head>
          <body>
            <h2>{title}</h2>
            <table>
              <thead><tr>{head_html}</tr></thead>
              <tbody>{body_html}</tbody>
            </table>
          </body>
        </html>
        """

    def _save_pdf(self, html: str, default_name: str):
        path, _ = QFileDialog.getSaveFileName(self, "Guardar PDF", default_name, "PDF Files (*.pdf)")
        if not path:
            return
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(path)
        doc = QTextDocument()
        doc.setHtml(html)
        doc.print(printer)

    def export_sales_pdf(self):
        # Export ventas por día como PDF
        headers = [self.sales_by_day.horizontalHeaderItem(i).text() for i in range(self.sales_by_day.columnCount())]
        rows = []
        for r in range(self.sales_by_day.rowCount()):
            rows.append([self.sales_by_day.item(r, c).text() if self.sales_by_day.item(r, c) else '' for c in range(self.sales_by_day.columnCount())])
        html = self._table_to_html("Ventas por Día", headers, rows)
        self._save_pdf(html, "ventas_por_dia.pdf")

    def export_top_pdf(self):
        headers = [self.top_products.horizontalHeaderItem(i).text() for i in range(self.top_products.columnCount())]
        rows = []
        for r in range(self.top_products.rowCount()):
            rows.append([self.top_products.item(r, c).text() if self.top_products.item(r, c) else '' for c in range(self.top_products.columnCount())])
        html = self._table_to_html("Top Productos", headers, rows)
        self._save_pdf(html, "top_productos.pdf")
