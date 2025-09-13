from PySide6.QtWidgets import QDialog, QVBoxLayout, QFormLayout, QLineEdit, QPushButton, QMessageBox, QDateEdit
from PySide6.QtCore import QDate

from app.db.repositories import ProductRepository
from app.db.models import SessionLocal

class BatchFormDialog(QDialog):
    def __init__(self, product_id, batch_id=None):
        super().__init__()
        self.product_id = product_id
        self.batch_id = batch_id
        self.setWindowTitle("Agregar/Editar Lote")
        self.setMinimumWidth(400)

        self.init_ui()
        if self.batch_id:
            self.load_batch_data()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        self.batch_number_input = QLineEdit()
        self.expiration_date_input = QDateEdit()
        self.expiration_date_input.setCalendarPopup(True)
        self.expiration_date_input.setDate(QDate.currentDate())
        self.stock_input = QLineEdit()

        form_layout.addRow("Número de Lote:", self.batch_number_input)
        form_layout.addRow("Fecha de Vencimiento:", self.expiration_date_input)
        form_layout.addRow("Stock:", self.stock_input)

        main_layout.addLayout(form_layout)

        # Buttons
        self.save_button = QPushButton("Guardar")
        self.save_button.clicked.connect(self.save_batch)
        main_layout.addWidget(self.save_button)

    def load_batch_data(self):
        db = SessionLocal()
        repo = ProductRepository(db)
        batch = repo.get_batch_by_id(self.batch_id)
        if batch:
            self.batch_number_input.setText(batch.batch_number)
            self.expiration_date_input.setDate(QDate.fromString(batch.expiration_date.strftime("%Y-%m-%d"), "yyyy-MM-dd"))
            self.stock_input.setText(str(batch.stock))
        db.close()

    def save_batch(self):
        db = SessionLocal()
        repo = ProductRepository(db)

        try:
            stock = int(self.stock_input.text())
        except ValueError:
            QMessageBox.warning(self, "Error de Validación", "El stock debe ser un número.")
            return

        batch_data = {
            "product_id": self.product_id,
            "batch_number": self.batch_number_input.text(),
            "expiration_date": self.expiration_date_input.date().toPython(),
            "stock": stock
        }

        if self.batch_id:
            repo.update_batch(self.batch_id, batch_data)
        else:
            repo.create_batch_for_product(batch_data)

        db.close()
        self.accept()