from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QLabel,
    QHeaderView,
    QMessageBox,
    QDialog,
    QFormLayout,
    QDialogButtonBox,
    QDateEdit,
    QInputDialog,
)
from PySide6.QtCore import Qt, QDate

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import Supplier, Product, Batch, Purchase, PurchaseItem, KardexMovement
from app.core.config import settings
from app.core.logging import logger


class SupplierFormDialog(QDialog):
    def __init__(self, db_session, supplier=None, parent=None):
        super().__init__(parent)
        self.db_session = db_session
        self.supplier = supplier
        self.setWindowTitle("Nuevo Proveedor" if supplier is None else "Editar Proveedor")
        self.setModal(True)
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout(self)

        self.name_input = QLineEdit()
        self.contact_person_input = QLineEdit()
        self.phone_input = QLineEdit()
        self.email_input = QLineEdit()
        self.address_input = QLineEdit()

        layout.addRow("Nombre:", self.name_input)
        layout.addRow("Persona de Contacto:", self.contact_person_input)
        layout.addRow("Teléfono:", self.phone_input)
        layout.addRow("Email:", self.email_input)
        layout.addRow("Dirección:", self.address_input)

        if self.supplier:
            self.name_input.setText(self.supplier.name)
            self.contact_person_input.setText(self.supplier.contact_person or "")
            self.phone_input.setText(self.supplier.phone or "")
            self.email_input.setText(self.supplier.email or "")
            self.address_input.setText(self.supplier.address or "")

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_supplier_data(self):
        return {
            "name": self.name_input.text().strip(),
            "contact_person": self.contact_person_input.text().strip(),
            "phone": self.phone_input.text().strip(),
            "email": self.email_input.text().strip(),
            "address": self.address_input.text().strip(),
        }


class PurchasesScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.db_session = self.get_db_session()
        self.setup_ui()
        self.load_suppliers()

    def get_db_session(self):
        engine = create_engine(settings.DATABASE_URL)
        Session = sessionmaker(bind=engine)
        return Session()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)

        # Supplier Management
        supplier_label = QLabel("Gestión de Proveedores")
        supplier_label.setStyleSheet("font-weight: bold;")
        main_layout.addWidget(supplier_label)

        supplier_button_layout = QHBoxLayout()
        add_supplier_button = QPushButton("Agregar Proveedor")
        add_supplier_button.clicked.connect(self.add_supplier)
        supplier_button_layout.addWidget(add_supplier_button)

        edit_supplier_button = QPushButton("Editar Proveedor")
        edit_supplier_button.clicked.connect(self.edit_supplier)
        supplier_button_layout.addWidget(edit_supplier_button)

        delete_supplier_button = QPushButton("Eliminar Proveedor")
        delete_supplier_button.clicked.connect(self.delete_supplier)
        supplier_button_layout.addWidget(delete_supplier_button)
        main_layout.addLayout(supplier_button_layout)

        self.supplier_table = QTableWidget()
        self.supplier_table.setColumnCount(5)
        self.supplier_table.setHorizontalHeaderLabels(["ID", "Nombre", "Contacto", "Teléfono", "Email"])
        self.supplier_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.supplier_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.supplier_table.setEditTriggers(QTableWidget.NoEditTriggers)
        main_layout.addWidget(self.supplier_table)

        # Purchase Entry
        purchase_label = QLabel("Registro de Compras")
        purchase_label.setStyleSheet("font-weight: bold;")
        main_layout.addWidget(purchase_label)

        purchase_controls = QHBoxLayout()
        self.product_search_input = QLineEdit()
        self.product_search_input.setPlaceholderText("Buscar producto por nombre o SKU")
        add_item_btn = QPushButton("Agregar Ítem")
        add_item_btn.clicked.connect(self.add_item)
        purchase_controls.addWidget(self.product_search_input)
        purchase_controls.addWidget(add_item_btn)
        main_layout.addLayout(purchase_controls)

        self.items_table = QTableWidget()
        self.items_table.setColumnCount(6)
        self.items_table.setHorizontalHeaderLabels(["Producto", "Lote", "Vence", "Cantidad", "Costo Unit.", "Subtotal"])
        self.items_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.items_table.setEditTriggers(QTableWidget.NoEditTriggers)
        main_layout.addWidget(self.items_table)

        actions_layout = QHBoxLayout()
        save_purchase_btn = QPushButton("Registrar Compra")
        save_purchase_btn.clicked.connect(self.save_purchase)
        actions_layout.addWidget(save_purchase_btn)
        main_layout.addLayout(actions_layout)

    def load_suppliers(self):
        suppliers = self.db_session.query(Supplier).all()
        self.supplier_table.setRowCount(len(suppliers))
        for row, supplier in enumerate(suppliers):
            self.supplier_table.setItem(row, 0, QTableWidgetItem(str(supplier.id)))
            self.supplier_table.setItem(row, 1, QTableWidgetItem(supplier.name))
            self.supplier_table.setItem(row, 2, QTableWidgetItem(supplier.contact_person or ""))
            self.supplier_table.setItem(row, 3, QTableWidgetItem(supplier.phone or ""))
            self.supplier_table.setItem(row, 4, QTableWidgetItem(supplier.email or ""))

    def add_supplier(self):
        dialog = SupplierFormDialog(self.db_session, parent=self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_supplier_data()
            if not data["name"]:
                QMessageBox.warning(self, "Error", "El nombre del proveedor no puede estar vacío.")
                return

            new_supplier = Supplier(**data)
            self.db_session.add(new_supplier)
            try:
                self.db_session.commit()
                QMessageBox.information(self, "Éxito", "Proveedor agregado correctamente.")
                logger.info(f"Proveedor agregado: {new_supplier.name}")
                self.load_suppliers()
            except Exception as e:
                self.db_session.rollback()
                QMessageBox.critical(self, "Error", f"Error al agregar proveedor: {e}")
                logger.error(f"Error al agregar proveedor: {e}")

    def edit_supplier(self):
        selected_rows = self.supplier_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Selección", "Por favor, seleccione un proveedor para editar.")
            return

        row = selected_rows[0].row()
        supplier_id = int(self.supplier_table.item(row, 0).text())
        supplier = self.db_session.query(Supplier).get(supplier_id)

        if supplier:
            dialog = SupplierFormDialog(self.db_session, supplier=supplier, parent=self)
            if dialog.exec() == QDialog.Accepted:
                data = dialog.get_supplier_data()
                if not data["name"]:
                    QMessageBox.warning(self, "Error", "El nombre del proveedor no puede estar vacío.")
                    return
                
                supplier.name = data["name"]
                supplier.contact_person = data["contact_person"]
                supplier.phone = data["phone"]
                supplier.email = data["email"]
                supplier.address = data["address"]
                
                try:
                    self.db_session.commit()
                    QMessageBox.information(self, "Éxito", "Proveedor editado correctamente.")
                    logger.info(f"Proveedor editado: {supplier.name}")
                    self.load_suppliers()
                except Exception as e:
                    self.db_session.rollback()
                    QMessageBox.critical(self, "Error", f"Error al editar proveedor: {e}")
                    logger.error(f"Error al editar proveedor: {e}")
        else:
            QMessageBox.warning(self, "Error", "Proveedor no encontrado.")

    def delete_supplier(self):
        selected_rows = self.supplier_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Selección", "Por favor, seleccione un proveedor para eliminar.")
            return

        row = selected_rows[0].row()
        supplier_id = int(self.supplier_table.item(row, 0).text())
        supplier = self.db_session.query(Supplier).get(supplier_id)

        if supplier:
            reply = QMessageBox.question(self, "Confirmar Eliminación", 
                                         f"¿Está seguro de que desea eliminar al proveedor {supplier.name}?",
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.db_session.delete(supplier)
                try:
                    self.db_session.commit()
                    QMessageBox.information(self, "Éxito", "Proveedor eliminado correctamente.")
                    logger.info(f"Proveedor eliminado: {supplier.name}")
                    self.load_suppliers()
                except Exception as e:
                    self.db_session.rollback()
                    QMessageBox.critical(self, "Error", f"Error al eliminar proveedor: {e}")
                    logger.error(f"Error al eliminar proveedor: {e}")
        else:
            QMessageBox.warning(self, "Error", "Proveedor no encontrado.")

    def find_product(self, query: str):
        q = query.strip()
        if not q:
            return None
        return self.db_session.query(Product).filter((Product.name.ilike(f"%{q}%")) | (Product.sku == q)).first()

    def add_item(self):
        query = self.product_search_input.text().strip()
        if not query:
            query, ok = QInputDialog.getText(self, "Producto", "Nombre o SKU:")
            if not ok:
                return
        product = self.find_product(query)
        if not product:
            QMessageBox.warning(self, "Producto", "No encontrado.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Agregar {product.name}")
        form = QFormLayout(dlg)
        batch_input = QLineEdit()
        exp_input = QDateEdit()
        exp_input.setCalendarPopup(True)
        exp_input.setDate(QDate.currentDate().addYears(1))
        qty_input = QLineEdit()
        cost_input = QLineEdit()
        form.addRow("Nº Lote:", batch_input)
        form.addRow("Vencimiento:", exp_input)
        form.addRow("Cantidad:", qty_input)
        form.addRow("Costo Unitario:", cost_input)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        if dlg.exec() != QDialog.Accepted:
            return
        try:
            batch_number = batch_input.text().strip()
            exp_dt = exp_input.date().toPython()
            qty = int(qty_input.text())
            unit_cost = float(cost_input.text())
        except Exception:
            QMessageBox.warning(self, "Datos", "Valores inválidos.")
            return
        row = self.items_table.rowCount()
        self.items_table.insertRow(row)
        self.items_table.setItem(row, 0, QTableWidgetItem(product.name))
        self.items_table.setItem(row, 1, QTableWidgetItem(batch_number))
        self.items_table.setItem(row, 2, QTableWidgetItem(exp_dt.strftime("%Y-%m-%d")))
        self.items_table.setItem(row, 3, QTableWidgetItem(str(qty)))
        self.items_table.setItem(row, 4, QTableWidgetItem(f"{unit_cost:.2f}"))
        self.items_table.setItem(row, 5, QTableWidgetItem(f"{qty * unit_cost:.2f}"))
        # store product id
        self.items_table.item(row, 0).setData(32, product.id)

    def save_purchase(self):
        if self.items_table.rowCount() == 0:
            QMessageBox.information(self, "Compra", "No hay ítems para registrar.")
            return
        selected = self.supplier_table.selectionModel().selectedRows()
        if not selected:
            QMessageBox.warning(self, "Proveedor", "Seleccione un proveedor en la tabla superior.")
            return
        supplier_id = int(self.supplier_table.item(selected[0].row(), 0).text())
        total = 0.0
        try:
            pur = Purchase(supplier_id=supplier_id, total_amount=0.0)
            self.db_session.add(pur)
            self.db_session.flush()
            from datetime import datetime
            for r in range(self.items_table.rowCount()):
                product_id = int(self.items_table.item(r, 0).data(32))
                product = self.db_session.query(Product).get(product_id)
                batch_number = self.items_table.item(r, 1).text()
                exp = self.items_table.item(r, 2).text()
                exp_dt = datetime.strptime(exp, "%Y-%m-%d")
                qty = int(self.items_table.item(r, 3).text())
                unit_cost = float(self.items_table.item(r, 4).text())
                subtotal = qty * unit_cost
                total += subtotal
                batch = (
                    self.db_session.query(Batch)
                    .filter(Batch.product_id == product_id, Batch.batch_number == batch_number)
                    .first()
                )
                if not batch:
                    batch = Batch(product_id=product_id, batch_number=batch_number, expiration_date=exp_dt, stock=0)
                    self.db_session.add(batch)
                    self.db_session.flush()
                batch.stock += qty
                pi = PurchaseItem(purchase_id=pur.id, product_id=product_id, batch_id=batch.id, quantity=qty, cost=unit_cost, subtotal=subtotal)
                self.db_session.add(pi)
                km = KardexMovement(product_id=product_id, batch_id=batch.id, movement_type='entry', quantity=qty, stock_after_movement=batch.stock, reference=f'Purchase #{pur.id}')
                self.db_session.add(km)
                product.cost = unit_cost
            pur.total_amount = total
            self.db_session.commit()
            QMessageBox.information(self, "Compra", f"Compra #{pur.id} registrada.")
            self.items_table.setRowCount(0)
        except Exception as e:
            self.db_session.rollback()
            QMessageBox.critical(self, "Compra", f"Error: {e}")
