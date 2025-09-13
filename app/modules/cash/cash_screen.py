from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
    QInputDialog,
    QDialog,
)
from PySide6.QtCore import Qt

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.session_manager import session_manager
from app.db.models import SessionLocal, CashDrawer, CashMovement, Payment, Sale
from app.core.backup import backup_database
from app.core.audit_logger import AuditLogger


class CashScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.db: Session = SessionLocal()
        self.init_ui()
        self.refresh()

    def init_ui(self):
        layout = QVBoxLayout(self)

        header = QLabel("Caja")
        header.setAlignment(Qt.AlignLeft)
        header.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(header)

        self.info_label = QLabel("")
        layout.addWidget(self.info_label)

        self.summary_table = QTableWidget()
        self.summary_table.setColumnCount(2)
        self.summary_table.setHorizontalHeaderLabels(["Concepto", "Monto"])
        self.summary_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.summary_table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.summary_table)

        actions = QHBoxLayout()
        self.open_button = QPushButton("Abrir Caja")
        self.open_button.clicked.connect(self.open_drawer)
        actions.addWidget(self.open_button)

        self.close_button = QPushButton("Cerrar Caja")
        self.close_button.clicked.connect(self.close_drawer)
        actions.addWidget(self.close_button)

        self.global_button = QPushButton("Cierre Global (Admin)")
        self.global_button.clicked.connect(self.show_global_closure)
        actions.addWidget(self.global_button)

        self.income_button = QPushButton("Ingreso Manual")
        self.income_button.clicked.connect(lambda: self.add_movement("income"))
        actions.addWidget(self.income_button)

        self.expense_button = QPushButton("Egreso Manual")
        self.expense_button.clicked.connect(lambda: self.add_movement("expense"))
        actions.addWidget(self.expense_button)

        layout.addLayout(actions)

    def screen_became_visible(self):
        self.refresh()

    def refresh(self):
        user = session_manager.get_current_user()
        if not user:
            self.info_label.setText("Sin sesiÃ³n activa")
            self.summary_table.setRowCount(0)
            self.open_button.setEnabled(False)
            self.close_button.setEnabled(False)
            self.global_button.setEnabled(False)
            return

        self.global_button.setEnabled(getattr(user.role, 'name', '') == 'admin')

        drawer = session_manager.get_active_cash_drawer()
        if not drawer:
            drawer = (
                self.db.query(CashDrawer)
                .filter(CashDrawer.user_id == user.id, CashDrawer.status == "open")
                .order_by(CashDrawer.opening_date.desc())
                .first()
            )
            if drawer:
                session_manager.set_active_cash_drawer(drawer)

        if not drawer:
            self.info_label.setText("No hay caja abierta.")
            self.open_button.setEnabled(True)
            self.close_button.setEnabled(False)
            self.summary_table.setRowCount(0)
            return

        self.open_button.setEnabled(False)
        self.close_button.setEnabled(True)
        self.income_button.setEnabled(True)
        self.expense_button.setEnabled(True)
        self.info_label.setText(
            f"Caja #{drawer.id} abierta: {drawer.opening_date:%Y-%m-%d %H:%M} | Monto inicial: S/ {drawer.opening_amount:.2f}"
        )

        incomes = (
            self.db.query(func.coalesce(func.sum(CashMovement.amount), 0.0))
            .filter(CashMovement.cash_drawer_id == drawer.id, CashMovement.movement_type == "income")
            .scalar()
        )
        expenses = (
            self.db.query(func.coalesce(func.sum(CashMovement.amount), 0.0))
            .filter(CashMovement.cash_drawer_id == drawer.id, CashMovement.movement_type == "expense")
            .scalar()
        )
        expected_cash = float(drawer.opening_amount) + float(incomes) + float(expenses)

        payments_q = (
            self.db.query(Payment.payment_method, func.sum(Payment.amount))
            .join(Sale, Payment.sale_id == Sale.id)
            .filter(Sale.sale_date >= drawer.opening_date)
            .group_by(Payment.payment_method)
            .all()
        )

        rows = [["Inicial", drawer.opening_amount], ["Ingresos", incomes], ["Egresos", expenses], ["Esperado en Caja", expected_cash]]
        self.summary_table.setRowCount(len(rows) + len(payments_q))
        r = 0
        for label, amount in rows:
            self.summary_table.setItem(r, 0, QTableWidgetItem(label))
            self.summary_table.setItem(r, 1, QTableWidgetItem(f"S/ {float(amount):.2f}"))
            r += 1
        for method, amount in payments_q:
            self.summary_table.setItem(r, 0, QTableWidgetItem(f"Pagos - {method}"))
            self.summary_table.setItem(r, 1, QTableWidgetItem(f"S/ {float(amount):.2f}"))
            r += 1

    def open_drawer(self):
        user = session_manager.get_current_user()
        if not user:
            QMessageBox.critical(self, "SesiÃ³n", "No hay usuario activo.")
            return
        if session_manager.get_active_cash_drawer():
            QMessageBox.information(self, "Caja", "Ya hay una caja abierta.")
            return
        amount, ok = QInputDialog.getDouble(self, "Abrir Caja", "Monto inicial:", 0.0, 0.0, 1_000_000.0, 2)
        if not ok:
            return
        try:
            drawer = CashDrawer(user_id=user.id, opening_amount=amount, status="open")
            self.db.add(drawer)
            self.db.commit()
            session_manager.set_active_cash_drawer(drawer)
            try:
                AuditLogger(self.db).log_event("CASH_OPEN", f"Caja #{drawer.id} abierta con {amount:.2f}")
            except Exception:
                pass
            QMessageBox.information(self, "Caja", f"Caja abierta con S/ {amount:.2f}")
            self.refresh()
        except Exception as e:
            self.db.rollback()
            QMessageBox.critical(self, "Error", f"No se pudo abrir la caja: {e}")

    def close_drawer(self):
        from sqlalchemy.sql import func as sqlfunc
        drawer = session_manager.get_active_cash_drawer()
        if not drawer:
            QMessageBox.warning(self, "Caja", "No hay caja abierta.")
            return
        incomes = (
            self.db.query(func.coalesce(func.sum(CashMovement.amount), 0.0))
            .filter(CashMovement.cash_drawer_id == drawer.id, CashMovement.movement_type == "income")
            .scalar()
        )
        expenses = (
            self.db.query(func.coalesce(func.sum(CashMovement.amount), 0.0))
            .filter(CashMovement.cash_drawer_id == drawer.id, CashMovement.movement_type == "expense")
            .scalar()
        )
        expected = float(drawer.opening_amount) + float(incomes) + float(expenses)
        counted, ok = QInputDialog.getDouble(self, "Cerrar Caja", f"Efectivo contado (esperado S/ {expected:.2f}):", expected, 0.0, 10_000_000.0, 2)
        if not ok:
            return
        try:
            drawer_db = self.db.query(CashDrawer).get(drawer.id)
            drawer_db.closing_amount = counted
            drawer_db.status = "closed"
            drawer_db.closing_date = sqlfunc.now()
            self.db.commit()
            session_manager.set_active_cash_drawer(None)
            try:
                AuditLogger(self.db).log_event("CASH_CLOSE", f"Caja #{drawer_db.id} cerrada contado {counted:.2f}")
            except Exception:
                pass
            QMessageBox.information(self, "Caja", "Caja cerrada correctamente.")
            self.refresh()
        except Exception as e:
            self.db.rollback()
            QMessageBox.critical(self, "Error", f"No se pudo cerrar la caja: {e}")

    def show_global_closure(self):
        user = session_manager.get_current_user()
        if not user or getattr(user.role, 'name', '') != 'admin':
            QMessageBox.warning(self, "Permiso", "Solo admin puede ver el cierre global.")
            return
        # Consolidado del dÃ­a (desde 00:00)
        from datetime import datetime, time
        today_start = datetime.combine(datetime.today().date(), time.min)
        dlg = QDialog(self)
        dlg.setWindowTitle("Cierre Global - Hoy")
        v = QVBoxLayout(dlg)
        table = QTableWidget()
        table.setColumnCount(2)
        table.setHorizontalHeaderLabels(["Concepto", "Monto"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        # Totales pagos por mÃ©todo en el dÃ­a
        pays = (
            self.db.query(Payment.payment_method, func.sum(Payment.amount))
            .join(Sale, Payment.sale_id == Sale.id)
            .filter(Sale.sale_date >= today_start)
            .group_by(Payment.payment_method)
            .all()
        )
        # Ingresos/Egresos de caja en el dÃ­a
        incomes = (
            self.db.query(func.coalesce(func.sum(CashMovement.amount), 0.0))
            .filter(CashMovement.movement_type == "income")
            .scalar()
        )
        expenses = (
            self.db.query(func.coalesce(func.sum(CashMovement.amount), 0.0))
            .filter(CashMovement.movement_type == "expense")
            .scalar()
        )
        rows = [["Ingresos Caja (dÃ­a)", incomes], ["Egresos Caja (dÃ­a)", expenses]]
        table.setRowCount(len(rows) + len(pays))
        r = 0
        for label, amount in rows:
            table.setItem(r, 0, QTableWidgetItem(label))
            table.setItem(r, 1, QTableWidgetItem(f"S/ {float(amount):.2f}"))
            r += 1
        for method, amount in pays:
            table.setItem(r, 0, QTableWidgetItem(f"Pagos - {method}"))
            table.setItem(r, 1, QTableWidgetItem(f"S/ {float(amount):.2f}"))
            r += 1
        v.addWidget(table)
        dlg.resize(480, 320)
        dlg.exec()
        # Backup automÃ¡tico al cierre global
        try:
            zip_path = backup_database()
            QMessageBox.information(self, "Backup", f"Backup diario creado:\n{zip_path}")
        except Exception as e:
            QMessageBox.warning(self, "Backup", f"No se pudo crear backup: {e}")

    def closeEvent(self, event):
        try:
            self.db.close()
        finally:
            super().closeEvent(event)

    def add_movement(self, mtype: str):
        drawer = session_manager.get_active_cash_drawer()
        if not drawer:
            QMessageBox.warning(self, "Caja", "Abra una caja primero.")
            return
        amt, ok = QInputDialog.getDouble(self, "Monto", "Monto:", 0.0, 0.0, 10_000_000.0, 2)
        if not ok or amt <= 0:
            return
        desc, ok2 = QInputDialog.getText(self, "DescripciÃ³n", "DescripciÃ³n:")
        if not ok2:
            return
        try:
            val = float(amt)
            if mtype == "expense":
                val = -abs(val)
            cm = CashMovement(
                cash_drawer_id=drawer.id,
                movement_type=mtype,
                amount=val,
                description=desc,
            )
            self.db.add(cm)
            self.db.commit()
            try:
                AuditLogger(self.db).log_event("CASH_MOVEMENT", f"{mtype} {val:.2f} - {desc}")
            except Exception:
                pass
            self.refresh()
        except Exception as e:
            self.db.rollback()
            QMessageBox.critical(self, "Error", f"No se pudo registrar el movimiento: {e}")

