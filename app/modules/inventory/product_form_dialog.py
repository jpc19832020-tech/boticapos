from PySide6.QtWidgets import QDialog, QVBoxLayout, QFormLayout, QLineEdit, QPushButton, QMessageBox, QComboBox
from PySide6.QtGui import QDoubleValidator

from app.db.repositories import ProductRepository
from app.db.models import SessionLocal, Product

class ProductFormDialog(QDialog):
    def __init__(self, product_id=None):
        super().__init__()
        self.product_id = product_id
        self.setWindowTitle("Agregar/Editar Producto")
        self.setMinimumWidth(400)

        self.init_ui()
        if self.product_id:
            self.load_product_data()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        self.name_input = QLineEdit()
        self.presentation_input = QLineEdit()
        self.concentration_input = QLineEdit()
        self.laboratory_input = QLineEdit()
        self.sku_input = QLineEdit()
        self.barcode_input = QLineEdit()
        self.price_input = QLineEdit()
        self.price_input.setValidator(QDoubleValidator(0.0, 999999.99, 2))
        self.cost_input = QLineEdit()
        self.cost_input.setValidator(QDoubleValidator(0.0, 999999.99, 2))
        self.status_input = QComboBox()
        self.status_input.addItems(["Activo", "Inactivo"])

        form_layout.addRow("Nombre:", self.name_input)
        form_layout.addRow("Presentación:", self.presentation_input)
        form_layout.addRow("Concentración:", self.concentration_input)
        form_layout.addRow("Laboratorio:", self.laboratory_input)
        form_layout.addRow("SKU:", self.sku_input)
        form_layout.addRow("Código de Barras:", self.barcode_input)
        form_layout.addRow("Precio:", self.price_input)
        form_layout.addRow("Costo:", self.cost_input)
        form_layout.addRow("Estado:", self.status_input)

        main_layout.addLayout(form_layout)

        # Buttons
        self.save_button = QPushButton("Guardar")
        self.save_button.clicked.connect(self.save_product)
        main_layout.addWidget(self.save_button)

    def load_product_data(self):
        db = SessionLocal()
        repo = ProductRepository(db)
        product = repo.get_product_by_id(self.product_id)
        if product:
            self.name_input.setText(product.name)
            self.presentation_input.setText(product.presentation)
            self.concentration_input.setText(product.concentration)
            self.laboratory_input.setText(product.laboratory)
            self.sku_input.setText(product.sku)
            self.barcode_input.setText(product.barcode)
            self.price_input.setText(str(product.price))
            self.cost_input.setText(str(product.cost))
            self.status_input.setCurrentText("Activo" if getattr(product, "is_active", True) else "Inactivo")
        db.close()

    def save_product(self):
        db = SessionLocal()
        repo = ProductRepository(db)

        try:
            price = float(self.price_input.text())
            cost = float(self.cost_input.text())
        except ValueError:
            QMessageBox.warning(self, "Error de Validación", "Precio de venta y costo deben ser números.")
            return

        product_data = {
            "name": self.name_input.text(),
            "presentation": self.presentation_input.text(),
            "concentration": self.concentration_input.text(),
            "laboratory": self.laboratory_input.text(),
            "sku": self.sku_input.text(),
            "barcode": self.barcode_input.text(),
            "price": price,
            "cost": cost,
            "is_active": (self.status_input.currentText() == "Activo")
        }

        if self.product_id:
            repo.update_product(self.product_id, product_data)
        else:
            repo.create_product(product_data)

        db.close()
        self.accept()
