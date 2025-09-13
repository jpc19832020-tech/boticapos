from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox, QComboBox, QFormLayout, QDoubleSpinBox, QSpinBox
from PySide6.QtCore import Qt
from app.core.config import settings
from PySide6.QtPrintSupport import QPrinterInfo
from app.core.logging import logger
from app.core.backup import backup_database, restore_database
from PySide6.QtWidgets import QFileDialog
import json
import os

class ConfigurationScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.load_settings()

    def setup_ui(self):
        main_layout = QVBoxLayout()

        title_label = QLabel("Configuración de la Aplicación")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        main_layout.addWidget(title_label)

        # Botica Data
        botica_data_label = QLabel("Datos de la Botica")
        botica_data_label.setStyleSheet("font-weight: bold;")
        main_layout.addWidget(botica_data_label)

        botica_form_layout = QFormLayout()
        self.botica_name_input = QLineEdit()
        self.botica_ruc_input = QLineEdit()
        self.botica_address_input = QLineEdit()
        self.botica_phone_input = QLineEdit()

        botica_form_layout.addRow("Nombre:", self.botica_name_input)
        botica_form_layout.addRow("RUC:", self.botica_ruc_input)
        botica_form_layout.addRow("Dirección:", self.botica_address_input)
        botica_form_layout.addRow("Teléfono:", self.botica_phone_input)
        main_layout.addLayout(botica_form_layout)

        # Discount Settings
        discount_settings_label = QLabel("Configuración de Descuentos")
        discount_settings_label.setStyleSheet("font-weight: bold;")
        main_layout.addWidget(discount_settings_label)

        discount_form_layout = QFormLayout()
        self.max_discount_seller_input = QDoubleSpinBox()
        self.max_discount_seller_input.setRange(0.00, 1.00)
        self.max_discount_seller_input.setSingleStep(0.01)
        self.max_discount_seller_input.setDecimals(2)
        discount_form_layout.addRow("Límite Descuento Vendedor (%):", self.max_discount_seller_input)
        main_layout.addLayout(discount_form_layout)

        # Inventory Parameters
        inventory_params_label = QLabel("Parámetros de Inventario")
        inventory_params_label.setStyleSheet("font-weight: bold;")
        main_layout.addWidget(inventory_params_label)

        inventory_form_layout = QFormLayout()
        self.expiration_alert_days_input = QSpinBox()
        self.expiration_alert_days_input.setRange(0, 365)
        inventory_form_layout.addRow("Días Alerta Vencimiento:", self.expiration_alert_days_input)

        self.default_minimum_stock_input = QSpinBox()
        self.default_minimum_stock_input.setRange(0, 1000)
        inventory_form_layout.addRow("Stock Mínimo por Defecto:", self.default_minimum_stock_input)
        main_layout.addLayout(inventory_form_layout)

        # Printer Settings
        printer_settings_label = QLabel("Configuración de Impresoras")
        printer_settings_label.setStyleSheet("font-weight: bold;")
        main_layout.addWidget(printer_settings_label)

        # 80mm Printer
        printer_80mm_layout = QHBoxLayout()
        printer_80mm_layout.addWidget(QLabel("Impresora de Tickets (80mm):"))
        self.printer_80mm_input = QComboBox()
        printer_80mm_layout.addWidget(self.printer_80mm_input)
        main_layout.addLayout(printer_80mm_layout)

        # A4 Printer
        printer_a4_layout = QHBoxLayout()
        printer_a4_layout.addWidget(QLabel("Impresora A4:"))
        self.printer_a4_input = QComboBox()
        printer_a4_layout.addWidget(self.printer_a4_input)
        main_layout.addLayout(printer_a4_layout)

        save_button = QPushButton("Guardar Configuración")
        save_button.clicked.connect(self.save_settings)
        main_layout.addWidget(save_button)

        backup_btn = QPushButton("Crear Backup (ZIP)")
        backup_btn.clicked.connect(self.create_backup)
        main_layout.addWidget(backup_btn)

        restore_btn = QPushButton("Restaurar Backup")
        restore_btn.clicked.connect(self.restore_backup)
        main_layout.addWidget(restore_btn)

        self.setLayout(main_layout)

    def load_settings(self):
        # Load botica data from settings object
        self.botica_name_input.setText(settings.BOTICA_NAME)
        self.botica_ruc_input.setText(settings.BOTICA_RUC)
        self.botica_address_input.setText(settings.BOTICA_ADDRESS)
        self.botica_phone_input.setText(settings.BOTICA_PHONE)

        # Load discount settings
        self.max_discount_seller_input.setValue(settings.MAX_DISCOUNT_PERCENTAGE_SELLER)

        # Load inventory parameters
        self.expiration_alert_days_input.setValue(settings.EXPIRATION_ALERT_DAYS)
        self.default_minimum_stock_input.setValue(settings.DEFAULT_MINIMUM_STOCK)

        # Load printer names from settings object
        names_80 = [self.printer_80mm_input.itemText(i) for i in range(self.printer_80mm_input.count())]
        if settings.PRINTER_80MM_NAME in names_80:
            self.printer_80mm_input.setCurrentText(settings.PRINTER_80MM_NAME)
        names_a4 = [self.printer_a4_input.itemText(i) for i in range(self.printer_a4_input.count())]
        if settings.PRINTER_A4_NAME in names_a4:
            self.printer_a4_input.setCurrentText(settings.PRINTER_A4_NAME)

    def save_settings(self):
        # Update settings object
        settings.BOTICA_NAME = self.botica_name_input.text().strip()
        settings.BOTICA_RUC = self.botica_ruc_input.text().strip()
        settings.BOTICA_ADDRESS = self.botica_address_input.text().strip()
        settings.BOTICA_PHONE = self.botica_phone_input.text().strip()

        settings.MAX_DISCOUNT_PERCENTAGE_SELLER = self.max_discount_seller_input.value()

        settings.EXPIRATION_ALERT_DAYS = self.expiration_alert_days_input.value()
        settings.DEFAULT_MINIMUM_STOCK = self.default_minimum_stock_input.value()

        settings.PRINTER_80MM_NAME = self.printer_80mm_input.currentText().strip()
        settings.PRINTER_A4_NAME = self.printer_a4_input.currentText().strip()

        # Save to .env file (or a dedicated config file)
        # For simplicity, we'll just update the .env file directly.
        # In a real app, you might use python-dotenv's set_key or a more robust config management.
        env_path = os.path.join(os.getcwd(), '.env')
        updated_lines = []
        
        # Read existing .env content
        existing_env_vars = {}
        if os.path.exists(env_path):
            with open(env_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and '=' in line and not line.startswith('#'):
                        key, value = line.split('=', 1)
                        existing_env_vars[key] = value

        # Update or add new values
        existing_env_vars["PRINTER_80MM_NAME"] = f"\"{settings.PRINTER_80MM_NAME}\""
        existing_env_vars["PRINTER_A4_NAME"] = f"\"{settings.PRINTER_A4_NAME}\""
        existing_env_vars["BOTICA_NAME"] = f"\"{settings.BOTICA_NAME}\""
        existing_env_vars["BOTICA_RUC"] = f"\"{settings.BOTICA_RUC}\""
        existing_env_vars["BOTICA_ADDRESS"] = f"\"{settings.BOTICA_ADDRESS}\""
        existing_env_vars["BOTICA_PHONE"] = f"\"{settings.BOTICA_PHONE}\""
        existing_env_vars["MAX_DISCOUNT_PERCENTAGE_SELLER"] = str(settings.MAX_DISCOUNT_PERCENTAGE_SELLER)
        existing_env_vars["EXPIRATION_ALERT_DAYS"] = str(settings.EXPIRATION_ALERT_DAYS)
        existing_env_vars["DEFAULT_MINIMUM_STOCK"] = str(settings.DEFAULT_MINIMUM_STOCK)

        # Write back to .env
        with open(env_path, 'w') as f:
            for key, value in existing_env_vars.items():
                f.write(f"{key}={value}\n")

        QMessageBox.information(self, "Configuración Guardada", "La configuración ha sido guardada.")
        logger.info("Configuración guardada.")

    def create_backup(self):
        try:
            zip_path = backup_database()
            QMessageBox.information(self, "Backup", f"Backup creado:\n{zip_path}")
        except Exception as e:
            QMessageBox.critical(self, "Backup", f"Error al crear backup: {e}")

    def restore_backup(self):
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar Backup", "", "ZIP Files (*.zip)")
        if not path:
            return
        try:
            restored = restore_database(path)
            QMessageBox.information(self, "Restauración", f"Base de datos restaurada en:\n{restored}\nReinicie la aplicación.")
        except Exception as e:
            QMessageBox.critical(self, "Restauración", f"Error al restaurar: {e}")

