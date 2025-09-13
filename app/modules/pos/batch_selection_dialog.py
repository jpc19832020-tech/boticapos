from PySide6.QtWidgets import QDialog, QVBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt

class BatchSelectionDialog(QDialog):
    def __init__(self, batches, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Seleccionar Lote")
        self.batches = batches
        self.selected_batch = None

        self.init_ui()
        self.populate_table()

    def init_ui(self):
        layout = QVBoxLayout(self)
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["N° Lote", "Fecha Venc.", "Stock"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.doubleClicked.connect(self.accept_selection)
        layout.addWidget(self.table)

        button_layout = QHBoxLayout()
        self.confirm_button = QPushButton("Confirmar")
        self.confirm_button.clicked.connect(self.accept_selection)
        self.cancel_button = QPushButton("Cancelar")
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.confirm_button)
        button_layout.addWidget(self.cancel_button)
        layout.addLayout(button_layout)

    def populate_table(self):
        self.table.setRowCount(len(self.batches))
        for row, batch in enumerate(self.batches):
            self.table.setItem(row, 0, QTableWidgetItem(batch.batch_number))
            self.table.setItem(row, 1, QTableWidgetItem(batch.expiration_date.strftime("%Y-%m-%d")))
            self.table.setItem(row, 2, QTableWidgetItem(str(batch.stock)))
            self.table.item(row, 0).setData(Qt.UserRole, batch) # Store the whole object
        
        # Pre-select the first row (FEFO batch)
        if self.batches:
            self.table.selectRow(0)

    def accept_selection(self):
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            return
        self.selected_batch = self.table.item(selected_rows[0].row(), 0).data(Qt.UserRole)
        self.accept()

    def get_selected_batch(self):
        return self.selected_batch
