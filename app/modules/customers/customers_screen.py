from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QLabel, QHeaderView, QMessageBox, QDialog, QFormLayout, QDialogButtonBox
from PySide6.QtCore import Qt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.models import Customer
from app.core.config import settings
from app.core.logging import logger

class CustomerFormDialog(QDialog):
    def __init__(self, db_session, customer=None, parent=None):
        super().__init__(parent)
        self.db_session = db_session
        self.customer = customer
        self.setWindowTitle("Nuevo Cliente" if customer is None else "Editar Cliente")
        self.setModal(True)
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout()

        self.dni_ruc_input = QLineEdit()
        self.name_input = QLineEdit()
        self.phone_input = QLineEdit()
        self.email_input = QLineEdit()
        self.address_input = QLineEdit()

        layout.addRow("DNI/RUC:", self.dni_ruc_input)
        layout.addRow("Nombre:", self.name_input)
        layout.addRow("Teléfono:", self.phone_input)
        layout.addRow("Email:", self.email_input)
        layout.addRow("Dirección:", self.address_input)

        if self.customer:
            self.dni_ruc_input.setText(self.customer.dni_ruc or "")
            self.name_input.setText(self.customer.name)
            self.phone_input.setText(self.customer.phone or "")
            self.email_input.setText(self.customer.email or "")
            self.address_input.setText(self.customer.address or "")

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

        self.setLayout(layout)

    def get_customer_data(self):
        return {
            "dni_ruc": self.dni_ruc_input.text().strip(),
            "name": self.name_input.text().strip(),
            "phone": self.phone_input.text().strip(),
            "email": self.email_input.text().strip(),
            "address": self.address_input.text().strip(),
        }

class CustomersScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.db_session = self.get_db_session()
        self.setup_ui()
        self.load_customers()

    def get_db_session(self):
        engine = create_engine(settings.DATABASE_URL)
        Session = sessionmaker(bind=engine)
        return Session()

    def setup_ui(self):
        main_layout = QVBoxLayout()

        # Customer Management
        customer_label = QLabel("Gestión de Clientes")
        customer_label.setStyleSheet("font-weight: bold;")
        main_layout.addWidget(customer_label)

        customer_button_layout = QHBoxLayout()
        add_customer_button = QPushButton("Agregar Cliente")
        add_customer_button.clicked.connect(self.add_customer)
        customer_button_layout.addWidget(add_customer_button)

        edit_customer_button = QPushButton("Editar Cliente")
        edit_customer_button.clicked.connect(self.edit_customer)
        customer_button_layout.addWidget(edit_customer_button)

        delete_customer_button = QPushButton("Eliminar Cliente")
        delete_customer_button.clicked.connect(self.delete_customer)
        customer_button_layout.addWidget(delete_customer_button)
        main_layout.addLayout(customer_button_layout)

        self.customer_table = QTableWidget()
        self.customer_table.setColumnCount(5)
        self.customer_table.setHorizontalHeaderLabels(["ID", "DNI/RUC", "Nombre", "Teléfono", "Email"])
        self.customer_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.customer_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.customer_table.setEditTriggers(QTableWidget.NoEditTriggers)
        main_layout.addWidget(self.customer_table)

        self.setLayout(main_layout)

    def load_customers(self):
        customers = self.db_session.query(Customer).all()
        self.customer_table.setRowCount(len(customers))
        for row, customer in enumerate(customers):
            self.customer_table.setItem(row, 0, QTableWidgetItem(str(customer.id)))
            self.customer_table.setItem(row, 1, QTableWidgetItem(customer.dni_ruc))
            self.customer_table.setItem(row, 2, QTableWidgetItem(customer.name))
            self.customer_table.setItem(row, 3, QTableWidgetItem(customer.phone))
            self.customer_table.setItem(row, 4, QTableWidgetItem(customer.email))

    def add_customer(self):
        dialog = CustomerFormDialog(self.db_session, parent=self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_customer_data()
            if not data["name"]:
                QMessageBox.warning(self, "Error", "El nombre del cliente no puede estar vacío.")
                return

            new_customer = Customer(**data)
            self.db_session.add(new_customer)
            try:
                self.db_session.commit()
                QMessageBox.information(self, "Éxito", "Cliente agregado correctamente.")
                logger.info(f"Cliente agregado: {new_customer.name}")
                self.load_customers()
            except Exception as e:
                self.db_session.rollback()
                QMessageBox.critical(self, "Error", f"Error al agregar cliente: {e}")
                logger.error(f"Error al agregar cliente: {e}")

    def edit_customer(self):
        selected_rows = self.customer_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Selección", "Por favor, seleccione un cliente para editar.")
            return

        row = selected_rows[0].row()
        customer_id = int(self.customer_table.item(row, 0).text())
        customer = self.db_session.query(Customer).get(customer_id)

        if customer:
            dialog = CustomerFormDialog(self.db_session, customer=customer, parent=self)
            if dialog.exec() == QDialog.Accepted:
                data = dialog.get_customer_data()
                if not data["name"]:
                    QMessageBox.warning(self, "Error", "El nombre del cliente no puede estar vacío.")
                    return
                
                customer.dni_ruc = data["dni_ruc"]
                customer.name = data["name"]
                customer.phone = data["phone"]
                customer.email = data["email"]
                customer.address = data["address"]
                
                try:
                    self.db_session.commit()
                    QMessageBox.information(self, "Éxito", "Cliente editado correctamente.")
                    logger.info(f"Cliente editado: {customer.name}")
                    self.load_customers()
                except Exception as e:
                    self.db_session.rollback()
                    QMessageBox.critical(self, "Error", f"Error al editar cliente: {e}")
                    logger.error(f"Error al editar cliente: {e}")
        else:
            QMessageBox.warning(self, "Error", "Cliente no encontrado.")

    def delete_customer(self):
        selected_rows = self.customer_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Selección", "Por favor, seleccione un cliente para eliminar.")
            return

        row = selected_rows[0].row()
        customer_id = int(self.customer_table.item(row, 0).text())
        customer = self.db_session.query(Customer).get(customer_id)

        if customer:
            reply = QMessageBox.question(self, "Confirmar Eliminación", 
                                         f"¿Está seguro de que desea eliminar al cliente {customer.name}?",
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.db_session.delete(customer)
                try:
                    self.db_session.commit()
                    QMessageBox.information(self, "Éxito", "Cliente eliminado correctamente.")
                    logger.info(f"Cliente eliminado: {customer.name}")
                    self.load_customers()
                except Exception as e:
                    self.db_session.rollback()
                    QMessageBox.critical(self, "Error", f"Error al eliminar cliente: {e}")
                    logger.error(f"Error al eliminar cliente: {e}")
        else:
            QMessageBox.warning(self, "Error", "Cliente no encontrado.")