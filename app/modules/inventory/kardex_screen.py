from PySide6.QtWidgets import QDialog, QVBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView

from app.db.repositories import ProductRepository
from app.db.models import SessionLocal

class KardexScreen(QDialog):
    def __init__(self, product_id):
        super().__init__()
        self.product_id = product_id
        self.setWindowTitle(f"Kardex del Producto #{self.product_id}")
        self.setMinimumWidth(800)

        self.init_ui()
        self.load_kardex()

    def init_ui(self):
        main_layout = QVBoxLayout(self)

        # Kardex Table
        self.kardex_table = QTableWidget()
        self.kardex_table.setColumnCount(6)
        self.kardex_table.setHorizontalHeaderLabels(["Fecha", "Tipo de Movimiento", "Lote", "Cantidad", "Saldo", "Referencia"])
        self.kardex_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        main_layout.addWidget(self.kardex_table)

    def load_kardex(self):
        db = SessionLocal()
        repo = ProductRepository(db)
        kardex_entries = repo.get_kardex_for_product(self.product_id)
        self.kardex_table.setRowCount(len(kardex_entries))
        for row, entry in enumerate(kardex_entries):
            self.kardex_table.setItem(row, 0, QTableWidgetItem(entry.movement_date.strftime("%Y-%m-%d %H:%M:%S")))
            self.kardex_table.setItem(row, 1, QTableWidgetItem(entry.movement_type))
            self.kardex_table.setItem(row, 2, QTableWidgetItem(entry.batch.batch_number if entry.batch else "N/A"))
            self.kardex_table.setItem(row, 3, QTableWidgetItem(str(entry.quantity)))
            self.kardex_table.setItem(row, 4, QTableWidgetItem(str(entry.stock_after_movement)))
            self.kardex_table.setItem(row, 5, QTableWidgetItem(str(entry.reference or ''))) 
        db.close()
