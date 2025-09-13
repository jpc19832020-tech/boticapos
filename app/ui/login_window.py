from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QCheckBox, QMessageBox, QDialog
from PySide6.QtCore import Qt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.models import User, CashDrawer
from app.auth.auth import authenticate_user, record_failed_login, check_lockout
from app.core.session_manager import session_manager
from app.core.config import settings
from app.core.logging import logger # Assuming logging is set up
from PySide6.QtWidgets import QInputDialog

class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("POS Botica - Iniciar Sesión")
        self.setGeometry(100, 100, 400, 250)
        self.setup_ui()
        self.db_session = self.get_db_session()

    def get_db_session(self):
        engine = create_engine(settings.DATABASE_URL)
        Session = sessionmaker(bind=engine)
        return Session()

    def setup_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setAlignment(Qt.AlignCenter)

        # Title
        title_label = QLabel("Iniciar Sesión")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 24px; font-weight: bold;")
        main_layout.addWidget(title_label)

        # Username
        username_layout = QHBoxLayout()
        username_label = QLabel("Usuario:")
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Ingrese su usuario")
        username_layout.addWidget(username_label)
        username_layout.addWidget(self.username_input)
        main_layout.addLayout(username_layout)

        # Password
        password_layout = QHBoxLayout()
        password_label = QLabel("Contraseña:")
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Ingrese su contraseña")
        self.password_input.setEchoMode(QLineEdit.Password)
        password_layout.addWidget(password_label)
        password_layout.addWidget(self.password_input)
        main_layout.addLayout(password_layout)

        # Remember Turn (checkbox)
        self.remember_turn_checkbox = QCheckBox("Recordar turno")
        main_layout.addWidget(self.remember_turn_checkbox)

        # Login Button
        login_button = QPushButton("Iniciar Sesión")
        login_button.clicked.connect(self.handle_login)
        main_layout.addWidget(login_button)

        self.setLayout(main_layout)

    def handle_login(self):
        username = self.username_input.text()
        password = self.password_input.text()

        user = authenticate_user(self.db_session, username, password)

        if user:
            if check_lockout(user):
                QMessageBox.warning(self, "Acceso Denegado", "Su cuenta está bloqueada. Intente de nuevo más tarde.")
                logger.warning(f"Intento de login de usuario bloqueado: {username}")
                return

            session_manager.start_session(user)
            QMessageBox.information(self, "Éxito", f"Bienvenido, {user.username}!")
            logger.info(f"Usuario {user.username} ha iniciado sesión.")

            # Check for open cash drawer
            open_cash_drawer = self.db_session.query(CashDrawer).filter_by(user_id=user.id, status="open").first()
            if not open_cash_drawer:
                QMessageBox.information(self, "Abrir Caja", "No hay una caja abierta para su usuario. Abriremos una ahora.")
                amount, ok = QInputDialog.getDouble(self, "Abrir Caja", "Monto inicial:", 0.0, 0.0, 1_000_000.0, 2)
                if ok:
                    try:
                        new_drawer = CashDrawer(user_id=user.id, opening_amount=amount, status="open")
                        self.db_session.add(new_drawer)
                        self.db_session.commit()
                        session_manager.set_active_cash_drawer(new_drawer)
                    except Exception as e:
                        self.db_session.rollback()
                        session_manager.end_session()
                        QMessageBox.critical(self, "Caja", f"No se pudo abrir la caja: {e}")
                        logger.error(f"Error abriendo caja para {user.username}: {e}")
                        return
                    self.accept_login()
                else:
                    session_manager.end_session()
                    QMessageBox.warning(self, "Sesión Terminada", "Debe abrir una caja para continuar. Sesión terminada.")
                    logger.warning(f"Usuario {user.username} no abrió caja y sesión fue terminada.")
                    return
            else:
                session_manager.set_active_cash_drawer(open_cash_drawer)
                self.accept_login() # Close login window and open main shell
        else:
            QMessageBox.warning(self, "Error de Autenticación", "Usuario o contraseña incorrectos.")
            logger.warning(f"Fallo de login para usuario: {username}")

    def accept_login(self):
        # This method will be called by the main application to close the login window
        # and proceed to the main shell.
        self.accept()

if __name__ == "__main__":
    app = QApplication([])
    login_window = LoginWindow()
    login_window.show()
    app.exec()

