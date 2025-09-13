from PySide6.QtWidgets import QDialog, QVBoxLayout, QTabWidget, QWidget, QTableWidget, QTableWidgetItem, QHeaderView

from app.db.repositories import ProductRepository
from app.db.models import SessionLocal
from app.core.config import settings

class AlertsDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Alertas de Inventario")
        self.setMinimumWidth(800)

        self.init_ui()
        self.load_alerts()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        tab_widget = QTabWidget()

        # Low Stock Tab
        low_stock_widget = QWidget()
        low_stock_layout = QVBoxLayout(low_stock_widget)
        self.low_stock_table = QTableWidget()
        self.low_stock_table.setColumnCount(4)
        self.low_stock_table.setHorizontalHeaderLabels(["ID", "Producto", "Stock Actual", "Stock Mínimo"])
        self.low_stock_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        low_stock_layout.addWidget(self.low_stock_table)
        tab_widget.addTab(low_stock_widget, "Stock Bajo")

        # Expiring Batches Tab
        expiring_batches_widget = QWidget()
        expiring_batches_layout = QVBoxLayout(expiring_batches_widget)
        self.expiring_batches_table = QTableWidget()
        self.expiring_batches_table.setColumnCount(4)
        self.expiring_batches_table.setHorizontalHeaderLabels(["ID Lote", "Producto", "Fecha de Vencimiento", "Stock"])
        self.expiring_batches_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        expiring_batches_layout.addWidget(self.expiring_batches_table)
        tab_widget.addTab(expiring_batches_widget, "Lotes por Vencer")

        main_layout.addWidget(tab_widget)

    def load_alerts(self):
        db = SessionLocal()
        repo = ProductRepository(db)

        # Load low stock products
        low_stock_products = repo.get_low_stock_products()
        self.low_stock_table.setRowCount(len(low_stock_products))
        for row, product in enumerate(low_stock_products):
            total_stock = sum(batch.stock for batch in product.batches)
            self.low_stock_table.setItem(row, 0, QTableWidgetItem(str(product.id)))
            self.low_stock_table.setItem(row, 1, QTableWidgetItem(product.name))
            self.low_stock_table.setItem(row, 2, QTableWidgetItem(str(total_stock)))
            self.low_stock_table.setItem(row, 3, QTableWidgetItem(str(product.minimum_stock)))

        # Load expiring batches
        expiring_batches = repo.get_expiring_batches(settings.EXPIRATION_ALERT_DAYS)
        self.expiring_batches_table.setRowCount(len(expiring_batches))
        for row, batch in enumerate(expiring_batches):
            self.expiring_batches_table.setItem(row, 0, QTableWidgetItem(str(batch.id)))
            self.expiring_batches_table.setItem(row, 1, QTableWidgetItem(batch.product.name))
            self.expiring_batches_table.setItem(row, 2, QTableWidgetItem(batch.expiration_date.strftime("%Y-%m-%d")))
            self.expiring_batches_table.setItem(row, 3, QTableWidgetItem(str(batch.stock)))

        db.close()