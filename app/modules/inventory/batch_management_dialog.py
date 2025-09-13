from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox

from app.db.repositories import ProductRepository
from app.db.models import SessionLocal
from app.core.audit_logger import AuditLogger
from app.modules.inventory.batch_form_dialog import BatchFormDialog

class BatchManagementDialog(QDialog):
    def __init__(self, product_id):
        super().__init__()
        self.product_id = product_id
        self.setWindowTitle(f"Gestionar Lotes para Producto #{self.product_id}")
        self.setMinimumWidth(600)

        self.init_ui()
        self.load_batches()

    def init_ui(self):
        main_layout = QVBoxLayout(self)

        # Actions
        actions_layout = QHBoxLayout()
        self.add_batch_button = QPushButton("Agregar Lote")
        self.add_batch_button.clicked.connect(self.add_batch)
        actions_layout.addWidget(self.add_batch_button)

        self.edit_batch_button = QPushButton("Editar Lote")
        self.edit_batch_button.clicked.connect(self.edit_batch)
        actions_layout.addWidget(self.edit_batch_button)

        self.delete_batch_button = QPushButton("Eliminar Lote")
        self.delete_batch_button.clicked.connect(self.delete_batch)
        actions_layout.addWidget(self.delete_batch_button)
        self.adjust_button = QPushButton("Ajustar Stock")
        self.adjust_button.clicked.connect(self.adjust_stock)
        actions_layout.addWidget(self.adjust_button)
        main_layout.addLayout(actions_layout)

        # Batches Table
        self.batches_table = QTableWidget()
        self.batches_table.setColumnCount(4)
        self.batches_table.setHorizontalHeaderLabels(["ID", "Número de Lote", "Fecha de Vencimiento", "Stock"])
        self.batches_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.batches_table.setEditTriggers(QTableWidget.NoEditTriggers)
        main_layout.addWidget(self.batches_table)

    def load_batches(self):
        db = SessionLocal()
        repo = ProductRepository(db)
        batches = repo.get_batches_for_product(self.product_id)
        self.batches_table.setRowCount(len(batches))
        for row, batch in enumerate(batches):
            self.batches_table.setItem(row, 0, QTableWidgetItem(str(batch.id)))
            self.batches_table.setItem(row, 1, QTableWidgetItem(batch.batch_number))
            self.batches_table.setItem(row, 2, QTableWidgetItem(batch.expiration_date.strftime("%Y-%m-%d")))
            self.batches_table.setItem(row, 3, QTableWidgetItem(str(batch.stock)))
        db.close()

    def add_batch(self):
        dialog = BatchFormDialog(product_id=self.product_id)
        if dialog.exec() == QDialog.Accepted:
            self.load_batches()

    def edit_batch(self):
        selected_rows = self.batches_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Seleccionar Lote", "Por favor, seleccione un lote de la tabla.")
            return
        batch_id = int(self.batches_table.item(selected_rows[0].row(), 0).text())
        dialog = BatchFormDialog(product_id=self.product_id, batch_id=batch_id)
        if dialog.exec() == QDialog.Accepted:
            self.load_batches()

    def delete_batch(self):
        selected_rows = self.batches_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Seleccionar Lote", "Por favor, seleccione un lote de la tabla.")
            return
        batch_id = int(self.batches_table.item(selected_rows[0].row(), 0).text())
        reply = QMessageBox.question(self, "Confirmar Eliminación", "¿Está seguro de que desea eliminar este lote?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            db = SessionLocal()
            repo = ProductRepository(db)
            repo.delete_batch(batch_id)
            db.close()
            self.load_batches()

    def adjust_stock(self):
        selected_rows = self.batches_table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Seleccionar Lote", "Por favor, seleccione un lote de la tabla.")
            return
        batch_id = int(self.batches_table.item(selected_rows[0].row(), 0).text())
        current_stock = int(self.batches_table.item(selected_rows[0].row(), 3).text())
        new_stock, ok = QInputDialog.getInt(self, "Ajuste de Stock", "Nuevo stock:", current_stock, 0, 1_000_000)
        if not ok or new_stock == current_stock:
            return
        from app.db.models import SessionLocal as _SL, Batch as _B, KardexMovement as _KM
        db = _SL()
        try:
            batch = db.query(_B).filter(_B.id == batch_id).with_for_update().first()
            if not batch:
                raise Exception("Lote no encontrado")
            diff = new_stock - batch.stock
            batch.stock = new_stock
            km = _KM(product_id=batch.product_id, batch_id=batch.id, movement_type='adjustment',
                     quantity=abs(diff), stock_after_movement=new_stock, reference='Ajuste manual')
            db.add(km)
            db.commit()
            try:
                AuditLogger(db).log_event("STOCK_ADJUST", f"Ajuste lote {batch.batch_number} -> {new_stock}")
            except Exception:
                pass
            self.load_batches()
            QMessageBox.information(self, "Ajuste", "Stock ajustado correctamente.")
        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Ajuste", f"Error: {e}")
        finally:
            db.close()
