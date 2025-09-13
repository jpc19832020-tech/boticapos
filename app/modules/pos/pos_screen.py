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
)
from PySide6.QtCore import Qt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.models import Product, Batch, Sale, SaleItem, Payment, CashMovement, KardexMovement, CashDrawer
from app.core.config import settings
from app.core.logging import logger
from app.core.session_manager import session_manager
from app.modules.pos.payment_dialog import PaymentDialog
from app.printing.print_service import print_sale_ticket_80mm, print_sale_a4
from app.core.audit_logger import AuditLogger
import datetime

class POSScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.db_session = self.get_db_session()
        self.setup_ui()
        self.cart_items = {} # {product_id: {'product': Product, 'batch': Batch, 'quantity': int, 'subtotal': float, 'discount': float}}
        self.total_discount = 0.0

    def get_db_session(self):
        engine = create_engine(settings.DATABASE_URL)
        Session = sessionmaker(bind=engine)
        return Session()

    def setup_ui(self):
        main_layout = QVBoxLayout()

        # Search Bar
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar producto por nombre o código de barras")
        self.search_input.returnPressed.connect(self.search_product)
        search_button = QPushButton("Buscar")
        search_button.clicked.connect(self.search_product)
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_button)
        main_layout.addLayout(search_layout)

        # Product Search Results Table
        self.product_table = QTableWidget()
        self.product_table.setColumnCount(5)
        self.product_table.setHorizontalHeaderLabels(["ID", "Producto", "Precio", "Stock", "Lote"])
        self.product_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.product_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.product_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.product_table.doubleClicked.connect(self.add_product_to_cart_from_table)
        main_layout.addWidget(self.product_table)

        # Cart Table
        cart_label = QLabel("Carrito de Compras")
        cart_label.setStyleSheet("font-weight: bold;")
        main_layout.addWidget(cart_label)

        self.cart_table = QTableWidget()
        self.cart_table.setColumnCount(6)
        self.cart_table.setHorizontalHeaderLabels(["ID", "Producto", "Lote", "Cantidad", "Precio Unit.", "Subtotal"])
        self.cart_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.cart_table.setEditTriggers(QTableWidget.NoEditTriggers)
        main_layout.addWidget(self.cart_table)

        # Total Amount
        total_layout = QHBoxLayout()
        total_layout.addStretch()
        self.total_label = QLabel("Total: S/ 0.00")
        self.total_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        total_layout.addWidget(self.total_label)
        main_layout.addLayout(total_layout)

        # Action Buttons
        button_layout = QHBoxLayout()
        open_drawer_button = QPushButton("Abrir Caja")
        open_drawer_button.clicked.connect(self.open_cash_drawer)
        button_layout.addWidget(open_drawer_button)

        close_drawer_button = QPushButton("Cerrar Caja")
        close_drawer_button.clicked.connect(self.close_cash_drawer)
        button_layout.addWidget(close_drawer_button)

        process_sale_button = QPushButton("Procesar Venta (F6)")
        process_sale_button.clicked.connect(self.open_payment_dialog)
        button_layout.addWidget(process_sale_button)

        suspend_sale_button = QPushButton("Suspender Venta")
        suspend_sale_button.clicked.connect(self.suspend_sale)
        button_layout.addWidget(suspend_sale_button)

        discount_item_button = QPushButton("Desc. Ítem (F8)")
        discount_item_button.clicked.connect(self.apply_item_discount)
        button_layout.addWidget(discount_item_button)

        discount_total_button = QPushButton("Desc. Total")
        discount_total_button.clicked.connect(self.apply_total_discount)
        button_layout.addWidget(discount_total_button)

        clear_cart_button = QPushButton("Vaciar Carrito")
        clear_cart_button.clicked.connect(self.clear_cart)
        button_layout.addWidget(clear_cart_button)

        annul_sale_button = QPushButton("Anular Venta")
        annul_sale_button.clicked.connect(self.annul_sale)
        button_layout.addWidget(annul_sale_button)
        main_layout.addLayout(button_layout)

        self.setLayout(main_layout)

    def search_product(self):
        search_term = self.search_input.text().strip()
        if not search_term:
            self.product_table.setRowCount(0)
            return

        products = self.db_session.query(Product).filter(
            (Product.name.ilike(f"%{search_term}%")) |
            (Product.barcode == search_term) |
            (Product.sku == search_term)
        ).all()

        self.product_table.setRowCount(len(products))
        for row, product in enumerate(products):
            # Find available batches for the product
            available_batches = self.db_session.query(Batch).filter(
                Batch.product_id == product.id,
                Batch.stock > 0,
                Batch.expiration_date > datetime.datetime.now() # Only non-expired batches
            ).order_by(Batch.expiration_date.asc()).all() # FEFO

            total_stock = sum(batch.stock for batch in available_batches)
            batch_info = ", ".join([f"Lote {b.batch_number} ({b.stock})" for b in available_batches])

            self.product_table.setItem(row, 0, QTableWidgetItem(str(product.id)))
            self.product_table.setItem(row, 1, QTableWidgetItem(product.name))
            self.product_table.setItem(row, 2, QTableWidgetItem(f"S/ {product.price:.2f}"))
            self.product_table.setItem(row, 3, QTableWidgetItem(str(total_stock)))
            self.product_table.setItem(row, 4, QTableWidgetItem(batch_info))

    def add_product_to_cart_from_table(self):
        selected_rows = self.product_table.selectionModel().selectedRows()
        if not selected_rows:
            return

        row = selected_rows[0].row()
        product_id = int(self.product_table.item(row, 0).text())
        product = self.db_session.query(Product).get(product_id)

        if not product:
            QMessageBox.warning(self, "Error", "Producto no encontrado.")
            return

        # For simplicity, auto-select the first available batch (FEFO)
        available_batches = self.db_session.query(Batch).filter(
            Batch.product_id == product.id,
            Batch.stock > 0,
            Batch.expiration_date > datetime.datetime.now()
        ).order_by(Batch.expiration_date.asc()).first()

        if not available_batches:
            QMessageBox.warning(self, "Stock Insuficiente", "No hay stock disponible para este producto.")
            return

        # Add 1 unit to cart
        self.add_product_to_cart(product, available_batches, 1)

    def add_product_to_cart(self, product: Product, batch: Batch, quantity: int):
        if product.id in self.cart_items:
            # Update existing item
            current_quantity = self.cart_items[product.id]['quantity']
            new_quantity = current_quantity + quantity
            if new_quantity > batch.stock:
                QMessageBox.warning(self, "Stock Insuficiente", f"Solo hay {batch.stock} unidades disponibles en este lote.")
                return
            self.cart_items[product.id]['quantity'] = new_quantity
            base_subtotal = new_quantity * product.price
            discount = self.cart_items[product.id].get('discount', 0.0)
            self.cart_items[product.id]['subtotal'] = max(0.0, base_subtotal - discount)
        else:
            # Add new item
            if quantity > batch.stock:
                QMessageBox.warning(self, "Stock Insuficiente", f"Solo hay {batch.stock} unidades disponibles en este lote.")
                return
            self.cart_items[product.id] = {
                'product': product,
                'batch': batch,
                'quantity': quantity,
                'discount': 0.0,
                'subtotal': quantity * product.price
            }
        self.update_cart_display()

    def update_cart_display(self):
        self.cart_table.setRowCount(0)
        total_amount = 0.0
        for row, item_data in enumerate(self.cart_items.values()):
            product = item_data['product']
            batch = item_data['batch']
            quantity = item_data['quantity']
            subtotal = item_data['subtotal']

            self.cart_table.insertRow(row)
            self.cart_table.setItem(row, 0, QTableWidgetItem(str(product.id)))
            self.cart_table.setItem(row, 1, QTableWidgetItem(product.name))
            self.cart_table.setItem(row, 2, QTableWidgetItem(batch.batch_number))
            self.cart_table.setItem(row, 3, QTableWidgetItem(str(quantity)))
            self.cart_table.setItem(row, 4, QTableWidgetItem(f"S/ {product.price:.2f}"))
            self.cart_table.setItem(row, 5, QTableWidgetItem(f"S/ {subtotal:.2f}"))
            total_amount += subtotal
        total_amount_after_total_discount = max(0.0, total_amount - self.total_discount)
        self.total_label.setText(f"Total: S/ {total_amount_after_total_discount:.2f}")

    def _current_user_is_admin(self) -> bool:
        u = session_manager.get_current_user()
        return bool(u and getattr(u, 'role', None) and u.role.name == 'admin')

    def apply_item_discount(self):
        # Require selected row
        selected = self.cart_table.selectionModel().selectedRows()
        if not selected:
            QMessageBox.information(self, "Descuento Ítem", "Seleccione un renglón del carrito.")
            return
        row = selected[0].row()
        product_id = int(self.cart_table.item(row, 0).text())
        item = self.cart_items.get(product_id)
        if not item:
            return
        base_subtotal = item['product'].price * item['quantity']
        from PySide6.QtWidgets import QInputDialog
        value, ok = QInputDialog.getDouble(self, "Descuento Ítem", "Monto de descuento:", 0.0, 0.0, base_subtotal, 2)
        if not ok:
            return
        # Enforce role-based cap for sellers
        if not self._current_user_is_admin():
            cap = float(getattr(settings, 'MAX_DISCOUNT_PERCENTAGE_SELLER', 0.10))
            max_discount = base_subtotal * cap
            if value > max_discount:
                QMessageBox.warning(self, "Tope de Descuento", f"Tope permitido: S/ {max_discount:.2f}")
                return
        # Apply
        item['discount'] = value
        item['subtotal'] = max(0.0, base_subtotal - value)
        # Audit
        try:
            AuditLogger(self.db_session).log_event(
                "DISCOUNT_ITEM",
                f"Desc. ítem {item['product'].name}: {value:.2f}",
            )
        except Exception:
            pass
        self.update_cart_display()

    def apply_total_discount(self):
        # Total discount on all items
        pre_total = sum(it['subtotal'] for it in self.cart_items.values())
        from PySide6.QtWidgets import QInputDialog
        value, ok = QInputDialog.getDouble(self, "Descuento Total", "Monto de descuento total:", 0.0, 0.0, pre_total, 2)
        if not ok:
            return
        if not self._current_user_is_admin():
            cap = float(getattr(settings, 'MAX_DISCOUNT_PERCENTAGE_SELLER', 0.10))
            max_discount = pre_total * cap
            if value > max_discount:
                QMessageBox.warning(self, "Tope de Descuento", f"Tope permitido: S/ {max_discount:.2f}")
                return
        self.total_discount = value
        try:
            AuditLogger(self.db_session).log_event(
                "DISCOUNT_TOTAL",
                f"Desc. total aplicado: {value:.2f}",
            )
        except Exception:
            pass
        self.update_cart_display()

    def _ensure_cash_drawer_open(self) -> bool:
        cd = session_manager.get_active_cash_drawer()
        if not cd:
            QMessageBox.warning(self, "Caja Cerrada", "No hay una caja abierta. Abra caja antes de vender.")
            return False
        return True

    def open_cash_drawer(self):
        user = session_manager.get_current_user()
        if not user:
            QMessageBox.critical(self, "Sesión", "No hay usuario activo.")
            return
        if session_manager.get_active_cash_drawer():
            QMessageBox.information(self, "Caja", "Ya hay una caja abierta.")
            return
        from PySide6.QtWidgets import QInputDialog
        amount, ok = QInputDialog.getDouble(self, "Abrir Caja", "Monto inicial:", 0.0, 0.0, 1_000_000.0, 2)
        if not ok:
            return
        try:
            drawer = CashDrawer(user_id=user.id, opening_amount=amount, status="open")
            self.db_session.add(drawer)
            self.db_session.commit()
            session_manager.set_active_cash_drawer(drawer)
            QMessageBox.information(self, "Caja", f"Caja abierta con S/ {amount:.2f}")
        except Exception as e:
            self.db_session.rollback()
            QMessageBox.critical(self, "Error", f"No se pudo abrir la caja: {e}")

    def close_cash_drawer(self):
        drawer = session_manager.get_active_cash_drawer()
        if not drawer:
            QMessageBox.warning(self, "Caja", "No hay una caja abierta.")
            return
        from sqlalchemy import func
        from PySide6.QtWidgets import QInputDialog
        # Compute expected
        incomes = (
            self.db_session.query(func.coalesce(func.sum(CashMovement.amount), 0.0))
            .filter(CashMovement.cash_drawer_id == drawer.id, CashMovement.movement_type == "income")
            .scalar()
        )
        expenses = (
            self.db_session.query(func.coalesce(func.sum(CashMovement.amount), 0.0))
            .filter(CashMovement.cash_drawer_id == drawer.id, CashMovement.movement_type == "expense")
            .scalar()
        )
        expected = float(drawer.opening_amount) + float(incomes) + float(expenses)
        counted, ok = QInputDialog.getDouble(self, "Cerrar Caja", f"Efectivo contado (esperado S/ {expected:.2f}):", expected, 0.0, 10_000_000.0, 2)
        if not ok:
            return
        try:
            drawer_db = self.db_session.query(CashDrawer).get(drawer.id)
            drawer_db.closing_amount = counted
            drawer_db.status = "closed"
            from sqlalchemy.sql import func as sqlfunc
            drawer_db.closing_date = sqlfunc.now()
            self.db_session.commit()
            session_manager.set_active_cash_drawer(None)
            QMessageBox.information(self, "Caja", "Caja cerrada correctamente.")
        except Exception as e:
            self.db_session.rollback()
            QMessageBox.critical(self, "Error", f"No se pudo cerrar la caja: {e}")

    def open_payment_dialog(self):
        if not self.cart_items:
            QMessageBox.information(self, "Carrito Vacío", "Agregue productos antes de cobrar.")
            return
        if not session_manager.get_current_user():
            QMessageBox.critical(self, "Sesión", "No hay usuario activo.")
            return
        if not self._ensure_cash_drawer_open():
            return

        total_amount = sum(item['subtotal'] for item in self.cart_items.values())
        dlg = PaymentDialog(total_amount, self)
        if dlg.exec() == QDialog.Accepted:
            payments = dlg.get_payment_data() or []
            self.process_sale(payments)
        else:
            logger.info("Pago cancelado por el usuario")

    def process_sale(self, payments: list):
        if not self._ensure_cash_drawer_open():
            return
        user = session_manager.get_current_user()
        if not user:
            QMessageBox.critical(self, "Sesión", "No hay usuario activo.")
            return

        total_amount = sum(item['subtotal'] for item in self.cart_items.values())
        discount_amount = float(self.total_discount)
        final_amount = total_amount - discount_amount

        try:
            new_sale = Sale(
                user_id=user.id,
                total_amount=total_amount,
                discount_amount=discount_amount,
                final_amount=final_amount,
                status="completed",
            )
            self.db_session.add(new_sale)
            self.db_session.flush()

            for item in self.cart_items.values():
                product: Product = item['product']
                batch: Batch = (
                    self.db_session.query(Batch).filter(Batch.id == item['batch'].id).with_for_update().first()
                )
                if not batch or batch.stock < item['quantity']:
                    raise Exception(f"Stock insuficiente para {product.name}")

                batch.stock -= item['quantity']
                si = SaleItem(
                    sale_id=new_sale.id,
                    product_id=product.id,
                    batch_id=batch.id,
                    quantity=item['quantity'],
                    price=product.price,
                    discount=0.0,
                    subtotal=item['subtotal'],
                )
                self.db_session.add(si)

                km = KardexMovement(
                    product_id=product.id,
                    batch_id=batch.id,
                    movement_type="exit",
                    quantity=item['quantity'],
                    stock_after_movement=batch.stock,
                    reference=f"Sale #{new_sale.id}",
                )
                self.db_session.add(km)

            cash_drawer = session_manager.get_active_cash_drawer()
            for p in payments:
                pay = Payment(
                    sale_id=new_sale.id,
                    payment_method=p['method'],
                    amount=float(p['amount']),
                )
                self.db_session.add(pay)

                if p['method'].lower() in ("efectivo", "cash") and cash_drawer:
                    cm = CashMovement(
                        cash_drawer_id=cash_drawer.id,
                        movement_type="income",
                        amount=float(p['amount']),
                        description=f"Pago venta #{new_sale.id}",
                    )
                    self.db_session.add(cm)

            self.db_session.commit()
            # Imprimir
            choice = QMessageBox.question(
                self,
                "Imprimir",
                "¿Imprimir ticket 80mm? (No = A4)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
            )
            if choice == QMessageBox.StandardButton.Yes:
                print_sale_ticket_80mm(new_sale.id)
            elif choice == QMessageBox.StandardButton.No:
                print_sale_a4(new_sale.id)
            QMessageBox.information(self, "Venta Completada", f"Venta #{new_sale.id} registrada.")
            logger.info(f"Venta #{new_sale.id} completada por {user.username}")
            self.cart_items = {}
            self.total_discount = 0.0
            self.update_cart_display()
        except Exception as e:
            self.db_session.rollback()
            logger.exception(e)
            QMessageBox.critical(self, "Error", f"No se pudo completar la venta: {e}")

    def suspend_sale(self):
        if not self.cart_items:
            QMessageBox.information(self, "Suspender Venta", "No hay productos en el carrito.")
            return
        user = session_manager.get_current_user()
        if not user:
            QMessageBox.critical(self, "Sesión", "No hay usuario activo.")
            return
        from app.db.models import SuspendedSale, SuspendedSaleItem
        total_amount = sum(item['subtotal'] for item in self.cart_items.values())
        try:
            s = SuspendedSale(user_id=user.id, total_amount=total_amount)
            self.db_session.add(s)
            self.db_session.flush()
            for item in self.cart_items.values():
                self.db_session.add(
                    SuspendedSaleItem(
                        suspended_sale_id=s.id,
                        product_id=item['product'].id,
                        batch_id=item['batch'].id,
                        quantity=item['quantity'],
                        price=item['product'].price,
                        discount=0.0,
                        subtotal=item['subtotal'],
                    )
                )
            self.db_session.commit()
            self.clear_cart()
            QMessageBox.information(self, "Suspender Venta", f"Venta suspendida #{s.id}.")
        except Exception as e:
            self.db_session.rollback()
            QMessageBox.critical(self, "Error", f"No se pudo suspender la venta: {e}")

    def resume_sale(self):
        from app.db.models import SuspendedSale
        from PySide6.QtWidgets import QInputDialog
        s_id, ok = QInputDialog.getInt(self, "Reanudar Venta", "ID de venta suspendida:", 1, 1)
        if not ok:
            return
        s = self.db_session.query(SuspendedSale).filter(SuspendedSale.id == s_id).first()
        if not s:
            QMessageBox.warning(self, "Reanudar Venta", "No se encontró la venta suspendida.")
            return
        try:
            self.clear_cart()
            for it in s.items:
                product = self.db_session.query(Product).get(it.product_id)
                batch = self.db_session.query(Batch).get(it.batch_id)
                if not product or not batch:
                    continue
                self.add_product_to_cart(product, batch, it.quantity)
            self.db_session.delete(s)
            self.db_session.commit()
            QMessageBox.information(self, "Reanudar Venta", f"Venta {s_id} cargada al carrito.")
        except Exception as e:
            self.db_session.rollback()
            QMessageBox.critical(self, "Error", f"No se pudo reanudar: {e}")

    def clear_cart(self):
        self.cart_items = {}
        self.update_cart_display()

    def annul_sale(self):
        user = session_manager.get_current_user()
        if not user or (not getattr(user, 'role', None) or user.role.name != 'admin'):
            QMessageBox.warning(self, "Permiso", "Solo un administrador puede anular ventas.")
            return
        from PySide6.QtWidgets import QInputDialog
        sale_id, ok = QInputDialog.getInt(self, "Anular Venta", "ID de venta a anular:", 1, 1)
        if not ok:
            return
        sale = self.db_session.query(Sale).filter(Sale.id == sale_id, Sale.status == 'completed').first()
        if not sale:
            QMessageBox.warning(self, "Venta", "No se encontró una venta completada con ese ID.")
            return
        try:
            # Reponer stock por lote y kardex de entrada
            for si in sale.sale_items:
                batch = self.db_session.query(Batch).filter(Batch.id == si.batch_id).with_for_update().first()
                if not batch:
                    continue
                batch.stock += si.quantity
                km = KardexMovement(
                    product_id=si.product_id,
                    batch_id=si.batch_id,
                    movement_type="entry",
                    quantity=si.quantity,
                    stock_after_movement=batch.stock,
                    reference=f"Sale #{sale.id} cancelled",
                )
                self.db_session.add(km)

            # Registrar egreso de efectivo por reembolso si aplica
            drawer = session_manager.get_active_cash_drawer()
            if drawer:
                for p in sale.payments:
                    if p.payment_method.lower() in ("efectivo", "cash"):
                        cm = CashMovement(
                            cash_drawer_id=drawer.id,
                            movement_type="expense",
                            amount=-float(p.amount),
                            description=f"Anulación venta #{sale.id}",
                        )
                        self.db_session.add(cm)

            sale.status = 'cancelled'
            self.db_session.commit()
            QMessageBox.information(self, "Venta", f"Venta #{sale_id} anulada.")
        except Exception as e:
            self.db_session.rollback()
            QMessageBox.critical(self, "Error", f"No se pudo anular la venta: {e}")
