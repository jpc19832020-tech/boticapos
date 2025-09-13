from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QDialog

from app.db.repositories import ProductRepository
from app.db.models import SessionLocal, Product
from app.modules.inventory.product_form_dialog import ProductFormDialog
from app.modules.inventory.batch_management_dialog import BatchManagementDialog
from app.modules.inventory.alerts_dialog import AlertsDialog
from app.modules.inventory.kardex_screen import KardexScreen

class InventoryScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.load_products()

    def init_ui(self):
        main_layout = QVBoxLayout(self)

        # Actions
        actions_layout = QHBoxLayout()
        self.add_product_button = QPushButton("Agregar Producto")
        self.add_product_button.clicked.connect(self.add_product)
        actions_layout.addWidget(self.add_product_button)

        self.edit_product_button = QPushButton("Editar Producto")
        self.edit_product_button.clicked.connect(self.edit_product)
        actions_layout.addWidget(self.edit_product_button)

        self.delete_product_button = QPushButton("Eliminar Producto")
        self.delete_product_button.clicked.connect(self.delete_product)
        actions_layout.addWidget(self.delete_product_button)

        self.manage_batches_button = QPushButton("Gestionar Lotes")
        self.manage_batches_button.clicked.connect(self.manage_batches)
        actions_layout.addWidget(self.manage_batches_button)

        self.alerts_button = QPushButton("Alertas")
        self.alerts_button.clicked.connect(self.show_alerts)
        actions_layout.addWidget(self.alerts_button)

        self.kardex_button = QPushButton("Ver Kardex")
        self.kardex_button.clicked.connect(self.show_kardex)
        actions_layout.addWidget(self.kardex_button)

        main_layout.addLayout(actions_layout)

        # Products Table
        self.products_table = QTableWidget()
        self.products_table.setColumnCount(9)
        self.products_table.setHorizontalHeaderLabels(["ID", "Nombre", "Presentación", "Concentración", "Laboratorio", "SKU", "Código de Barras", "Precio", "Costo"])
        self.products_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.products_table.setEditTriggers(QTableWidget.NoEditTriggers)
        main_layout.addWidget(self.products_table)

    def load_products(self):
        db = SessionLocal()
        repo = ProductRepository(db)
        products = repo.get_all_products()
        self.products_table.setRowCount(len(products))
        for row, product in enumerate(products):
            self.products_table.setItem(row, 0, QTableWidgetItem(str(product.id)))
            self.products_table.setItem(row, 1, QTableWidgetItem(product.name))
            self.products_table.setItem(row, 2, QTableWidgetItem(product.presentation))
            self.products_table.setItem(row, 3, QTableWidgetItem(product.concentration))
            self.products_table.setItem(row, 4, QTableWidgetItem(product.laboratory))
            self.products_table.setItem(row, 5, QTableWidgetItem(product.sku))
            self.products_table.setItem(row, 6, QTableWidgetItem(product.barcode))
            self.products_table.setItem(row, 7, QTableWidgetItem(f"{product.price:.2f}"))
            self.products_table.setItem(row, 8, QTableWidgetItem(f"{product.cost:.2f}"))
        db.close()

    def add_product(self):
        dialog = ProductFormDialog()
        if dialog.exec() == QDialog.Accepted:
            self.load_products()

    def edit_product(self):
        selected_rows = self.products_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Seleccionar Producto", "Por favor, seleccione un producto de la tabla.")
            return
        product_id = int(self.products_table.item(selected_rows[0].row(), 0).text())
        dialog = ProductFormDialog(product_id=product_id)
        if dialog.exec() == QDialog.Accepted:
            self.load_products()

    def delete_product(self):
        selected_rows = self.products_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Seleccionar Producto", "Por favor, seleccione un producto de la tabla.")
            return
        product_id = int(self.products_table.item(selected_rows[0].row(), 0).text())
        reply = QMessageBox.question(self, "Confirmar Eliminación", "¿Está seguro de que desea eliminar este producto?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            db = SessionLocal()
            repo = ProductRepository(db)
            repo.delete_product(product_id)
            db.close()
            self.load_products()

    def manage_batches(self):
        selected_rows = self.products_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Seleccionar Producto", "Por favor, seleccione un producto de la tabla.")
            return
        product_id = int(self.products_table.item(selected_rows[0].row(), 0).text())
        dialog = BatchManagementDialog(product_id=product_id)
        dialog.exec()

    def show_alerts(self):
        dialog = AlertsDialog()
        dialog.exec()

    def show_kardex(self):
        selected_rows = self.products_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Seleccionar Producto", "Por favor, seleccione un producto de la tabla.")
            return
        product_id = int(self.products_table.item(selected_rows[0].row(), 0).text())
        dialog = KardexScreen(product_id=product_id)
        dialog.exec()

        dialog.exec()
