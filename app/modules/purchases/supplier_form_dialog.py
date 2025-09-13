from PySide6.QtWidgets import QDialog, QVBoxLayout, QFormLayout, QLineEdit, QPushButton, QMessageBox

from app.db.repositories import SupplierRepository
from app.db.models import SessionLocal

class SupplierFormDialog(QDialog):
    def __init__(self, supplier_id=None):
        super().__init__()
        self.supplier_id = supplier_id
        self.setWindowTitle("Agregar/Editar Proveedor")
        self.setMinimumWidth(400)

        self.init_ui()
        if self.supplier_id:
            self.load_supplier_data()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        self.name_input = QLineEdit()
        self.contact_person_input = QLineEdit()
        self.phone_input = QLineEdit()
        self.email_input = QLineEdit()
        self.address_input = QLineEdit()

        form_layout.addRow("Nombre:", self.name_input)
        form_layout.addRow("Persona de Contacto:", self.contact_person_input)
        form_layout.addRow("Teléfono:", self.phone_input)
        form_layout.addRow("Email:", self.email_input)
        form_layout.addRow("Dirección:", self.address_input)

        main_layout.addLayout(form_layout)

        # Buttons
        self.save_button = QPushButton("Guardar")
        self.save_button.clicked.connect(self.save_supplier)
        main_layout.addWidget(self.save_button)

    def load_supplier_data(self):
        db = SessionLocal()
        repo = SupplierRepository(db)
        supplier = repo.get_supplier_by_id(self.supplier_id)
        if supplier:
            self.name_input.setText(supplier.name)
            self.contact_person_input.setText(supplier.contact_person)
            self.phone_input.setText(supplier.phone)
            self.email_input.setText(supplier.email)
            self.address_input.setText(supplier.address)
        db.close()

    def save_supplier(self):
        db = SessionLocal()
        repo = SupplierRepository(db)

        supplier_data = {
            "name": self.name_input.text(),
            "contact_person": self.contact_person_input.text(),
            "phone": self.phone_input.text(),
            "email": self.email_input.text(),
            "address": self.address_input.text(),
        }

        if self.supplier_id:
            repo.update_supplier(self.supplier_id, supplier_data)
        else:
            repo.create_supplier(supplier_data)

        db.close()
        self.accept()
