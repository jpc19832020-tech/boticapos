from app.modules.cash.cash_screen import CashScreen
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QLabel,
    QToolBar,
    QStatusBar,
    QStackedWidget,
    QSizePolicy,
    QMessageBox,
)
from PySide6.QtCore import Qt, Signal, QTimer, QEvent
from PySide6.QtGui import QAction
from PySide6.QtGui import QShortcut, QKeySequence

from app.core.session_manager import session_manager
from app.core.config import settings
from app.core.logging import logger


class _Placeholder(QWidget):
    def __init__(self, title: str):
        super().__init__()
        layout = QVBoxLayout(self)
        label = QLabel(title)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(label)


class MainShell(QMainWindow):
    logout_requested = Signal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("POS Botica")
        self.setMinimumSize(1024, 768)

        self.stacked = QStackedWidget()
        self.setCentralWidget(self.stacked)

        # Use real screens where available
        from app.modules.pos.pos_screen import POSScreen
        from app.modules.inventory.inventory_screen import InventoryScreen
        from app.modules.purchases.purchases_screen import PurchasesScreen
        self._screens = {
            "POS": POSScreen(),
            "Inventario": InventoryScreen(),
            "Compras": PurchasesScreen(),
            "Clientes": _Placeholder("Módulo Clientes"),
            "Caja": CashScreen(),
            "Reportes": _Placeholder("Módulo Reportes"),
            "Configuración": _Placeholder("Módulo Configuración"),
        }
        self._indices = {}
        for name, w in self._screens.items():
            self._indices[name] = self.stacked.addWidget(w)

        self._create_toolbar()
        self._create_statusbar()
        self._setup_inactivity_timer()
        self._setup_shortcuts()
        self._apply_permissions()

        self.show_module("POS")

    def _create_toolbar(self):
        tb = QToolBar("Main Toolbar")
        self.addToolBar(tb)

        self._actions = {}
        for name in [
            "POS",
            "Inventario",
            "Compras",
            "Clientes",
            "Caja",
            "Reportes",
            "Configuración",
        ]:
            act = QAction(name, self)
            act.triggered.connect(lambda checked=False, n=name: self.show_module(n))
            tb.addAction(act)
            self._actions[name] = act

        tb.addSeparator()
        logout_act = QAction("Cerrar Sesión", self)
        logout_act.triggered.connect(self.logout)
        tb.addAction(logout_act)

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        tb.addWidget(spacer)

        self.user_label = QLabel()
        tb.addWidget(self.user_label)

    def _create_statusbar(self):
        sb = QStatusBar()
        self.setStatusBar(sb)
        self._update_user_label()

    def _update_user_label(self):
        u = session_manager.get_current_user()
        self.user_label.setText(f"Usuario: {u.username} ({u.role.name})" if u else "Sin sesión")

    def _setup_inactivity_timer(self):
        self.inactivity_timer = QTimer(self)
        self.inactivity_timer.timeout.connect(self._on_inactivity)
        self.inactivity_timer.start(getattr(settings, "LOCKOUT_TIME_MINUTES", 15) * 60 * 1000)
        self.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.KeyPress, QEvent.MouseMove, QEvent.MouseButtonPress):
            if self.isVisible():
                self.inactivity_timer.start()
        return super().eventFilter(obj, event)

    def _on_inactivity(self):
        logger.info("Inactividad detectada. Cerrando sesión.")
        QMessageBox.information(self, "Inactividad", "Sesión cerrada por inactividad.")
        self.logout()

    def _setup_shortcuts(self):
        # F2 buscar, F6 cobro, F8 descuento, F12 cierre caja
        sc_search = QShortcut(QKeySequence("F2"), self)
        sc_search.activated.connect(self._shortcut_search)
        sc_pay = QShortcut(QKeySequence("F6"), self)
        sc_pay.activated.connect(self._shortcut_pay)
        sc_disc = QShortcut(QKeySequence("F8"), self)
        sc_disc.activated.connect(self._shortcut_discount)
        sc_close = QShortcut(QKeySequence("F12"), self)
        sc_close.activated.connect(self._shortcut_close_cash)

    def _get_pos_screen(self):
        w = self._screens.get("POS")
        return w if w else None

    def _shortcut_search(self):
        pos = self._get_pos_screen()
        if pos and hasattr(pos, 'search_input'):
            pos.search_input.setFocus()

    def _shortcut_pay(self):
        pos = self._get_pos_screen()
        if pos and hasattr(pos, 'open_payment_dialog'):
            pos.open_payment_dialog()

    def _shortcut_discount(self):
        pos = self._get_pos_screen()
        if pos and hasattr(pos, 'apply_total_discount'):
            pos.apply_total_discount()

    def _shortcut_close_cash(self):
        pos = self._get_pos_screen()
        if pos and hasattr(pos, 'close_cash_drawer'):
            pos.close_cash_drawer()

    def _apply_permissions(self):
        try:
            from app.auth.permissions import PERMISSIONS
        except Exception:
            PERMISSIONS = {}
        user = session_manager.get_current_user()
        role = user.role.name if user and getattr(user, 'role', None) else 'seller'
        perms = PERMISSIONS.get(role, {})
        required = {
            "POS": "can_sell",
            "Inventario": "can_view_stock",
            "Compras": "can_manage_purchases",
            "Clientes": "can_manage_customers",
            "Caja": "can_open_close_own_cash",
            "Reportes": "can_view_reports",
            "Configuración": "can_configure_app",
        }
        for name, key in required.items():
            act = self._actions.get(name)
            if act:
                act.setEnabled(bool(perms.get(key, False)))

    def show_module(self, name: str):
        if name in self._indices:
            self.stacked.setCurrentIndex(self._indices[name])
            self.statusBar().showMessage(f"Módulo {name} cargado", 2000)
        else:
            self.statusBar().showMessage(f"Módulo {name} no encontrado", 2000)

    def logout(self):
        logger.info(
            f"Usuario {session_manager.get_current_user().username if session_manager.get_current_user() else 'N/A'} ha cerrado sesión."
        )
        session_manager.end_session()
        self.logout_requested.emit()
        self.close()


