import sys
from PySide6.QtWidgets import QApplication

from app.ui.login_window import LoginWindow
from app.ui.main_shell import MainShell
from app.core.logging import setup_logging


class AppController:
    def __init__(self, app: QApplication):
        self.app = app
        self.main_shell = None
        self.login_window = None

        self.show_login()

    def show_login(self):
        self.login_window = LoginWindow()
        # Hook: when login succeeds, go to main window
        self.login_window.accept_login = self.show_main
        self.login_window.show()

    def show_main(self):
        if self.login_window:
            self.login_window.close()
            self.login_window = None

        self.main_shell = MainShell()
        # Allow logout to return to login
        self.main_shell.logout_requested.connect(self.handle_logout)
        self.main_shell.show()

    def handle_logout(self):
        if self.main_shell:
            self.main_shell.close()
            self.main_shell = None
        self.show_login()


if __name__ == "__main__":
    setup_logging()
    app = QApplication(sys.argv)
    controller = AppController(app)
    sys.exit(app.exec())
