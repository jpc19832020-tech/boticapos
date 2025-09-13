from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox
from app.auth.auth import authenticate_user
from app.auth.permissions import is_admin
from app.db.models import SessionLocal

class AdminAuthDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Autorización de Administrador")
        self.setModal(True)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Se requiere autorización de administrador para esta acción."))
        
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Usuario Administrador")
        layout.addWidget(self.username_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Contraseña")
        self.password_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.password_input)

        self.auth_button = QPushButton("Autorizar")
        self.auth_button.clicked.connect(self.handle_auth)
        layout.addWidget(self.auth_button)

    def handle_auth(self):
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()

        if not username or not password:
            QMessageBox.warning(self, "Error", "Por favor, ingrese usuario y contraseña.")
            return

        db = SessionLocal()
        try:
            user = authenticate_user(db, username, password)
            if user and is_admin(user):
                self.accept()
            else:
                QMessageBox.warning(self, "Autorización Fallida", "Credenciales de administrador incorrectas o el usuario no es administrador.")
                self.reject()
        finally:
            db.close()
