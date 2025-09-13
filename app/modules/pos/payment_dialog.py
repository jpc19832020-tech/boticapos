from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QComboBox, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QInputDialog
from PySide6.QtCore import Qt
from PySide6.QtGui import QDoubleValidator

class PaymentDialog(QDialog):
    def __init__(self, total_amount: float, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Realizar Pago")
        self.setFixedSize(500, 400)
        self.total_amount = total_amount
        self.paid_amount = 0.0
        self.change_amount = 0.0
        self.payments = [] # List to store individual payments

        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)

        # Total Amount Display
        total_layout = QHBoxLayout()
        total_layout.addWidget(QLabel("Monto Total:"))
        self.total_amount_label = QLabel(f"{self.total_amount:.2f}")
        self.total_amount_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        total_layout.addWidget(self.total_amount_label)
        total_layout.addStretch()
        self.round_button = QPushButton("Redondear")
        self.round_button.clicked.connect(self.round_total)
        total_layout.addWidget(self.round_button)
        main_layout.addLayout(total_layout)

        # Payment Input
        payment_input_layout = QHBoxLayout()
        self.payment_method_combo = QComboBox()
        self.payment_method_combo.addItems(["Efectivo", "Tarjeta", "Yape", "Plin"])
        payment_input_layout.addWidget(self.payment_method_combo)

        self.amount_input = QLineEdit()
        self.amount_input.setPlaceholderText("Monto a pagar")
        self.amount_input.setValidator(QDoubleValidator(0.0, 999999.99, 2))
        payment_input_layout.addWidget(self.amount_input)

        self.add_payment_button = QPushButton("Agregar Pago")
        self.add_payment_button.clicked.connect(self.add_payment)
        payment_input_layout.addWidget(self.add_payment_button)
        main_layout.addLayout(payment_input_layout)

        # Payments Table
        self.payments_table = QTableWidget()
        self.payments_table.setColumnCount(2)
        self.payments_table.setHorizontalHeaderLabels(["Método", "Monto"])
        self.payments_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.payments_table.setEditTriggers(QTableWidget.NoEditTriggers)
        main_layout.addWidget(self.payments_table)

        # Paid Amount and Change Display
        summary_layout = QVBoxLayout()
        self.paid_amount_label = QLabel("Monto Pagado: 0.00")
        self.change_amount_label = QLabel("Cambio: 0.00")
        summary_layout.addWidget(self.paid_amount_label)
        summary_layout.addWidget(self.change_amount_label)
        main_layout.addLayout(summary_layout)

        # Action Buttons
        button_layout = QHBoxLayout()
        self.confirm_button = QPushButton("Confirmar Pago")
        self.confirm_button.clicked.connect(self.accept)
        self.confirm_button.setEnabled(False) # Disable until full amount is paid
        button_layout.addWidget(self.confirm_button)

        self.cancel_button = QPushButton("Cancelar")
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_button)
        main_layout.addLayout(button_layout)

    def round_total(self):
        options = ["0.10", "0.50", "1.00"]
        item, ok = QInputDialog.getItem(self, "Redondear Total", "Redondear a la unidad más cercana:", options, 0, False)
        if ok and item:
            rounding_unit = float(item)
            original_total = self.total_amount
            rounded_total = round(original_total / rounding_unit) * rounding_unit
            self.total_amount = rounded_total
            self.total_amount_label.setText(f"{self.total_amount:.2f}")
            self.update_summary()

    def add_payment(self):
        method = self.payment_method_combo.currentText()
        try:
            amount = float(self.amount_input.text())
        except ValueError:
            QMessageBox.warning(self, "Monto Inválido", "Ingrese un monto numérico válido.")
            return

        if amount <= 0:
            QMessageBox.warning(self, "Monto Inválido", "El monto debe ser mayor que cero.")
            return

        self.payments.append({'method': method, 'amount': amount})
        self.paid_amount += amount
        self.update_payments_table()
        self.update_summary()
        self.amount_input.clear()

    def update_payments_table(self):
        self.payments_table.setRowCount(len(self.payments))
        for row, payment in enumerate(self.payments):
            self.payments_table.setItem(row, 0, QTableWidgetItem(payment['method']))
            self.payments_table.setItem(row, 1, QTableWidgetItem(f"{payment['amount']:.2f}"))

    def update_summary(self):
        self.paid_amount_label.setText(f"Monto Pagado: {self.paid_amount:.2f}")
        
        remaining_to_pay = self.total_amount - self.paid_amount
        if remaining_to_pay <= 0:
            self.change_amount = abs(remaining_to_pay)
            self.change_amount_label.setText(f"Cambio: {self.change_amount:.2f}")
            self.confirm_button.setEnabled(True)
            self.amount_input.setEnabled(False)
            self.add_payment_button.setEnabled(False)
        else:
            self.change_amount = 0.0
            self.change_amount_label.setText(f"Faltante: {remaining_to_pay:.2f}")
            self.confirm_button.setEnabled(False)
            self.amount_input.setEnabled(True)
            self.add_payment_button.setEnabled(True)

    def get_payment_data(self):
        return self.payments

if __name__ == "__main__":
    from PySide6.QtWidgets import QApplication
    import sys

    app = QApplication(sys.argv)
    dialog = PaymentDialog(total_amount=123.45)
    if dialog.exec() == QDialog.Accepted:
        print("Pago confirmado!")
        payment_data = dialog.get_payment_data()
        print(f"Monto Total: {dialog.total_amount}")
        print(f"Monto Pagado: {dialog.paid_amount}")
        print(f"Cambio: {dialog.change_amount}")
        print(f"Pagos: {payment_data}")
    else:
        print("Pago cancelado.")
    sys.exit(app.exec())
