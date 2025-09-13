import pytest
from PySide6.QtWidgets import QApplication, QLineEdit, QPushButton, QMessageBox, QDialog
from PySide6.QtCore import Qt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.models import Base, User, Role, CashDrawer
from app.auth.auth import hash_password
from app.core.config import settings
from app.ui.login_window import LoginWindow
from app.modules.cash.cash_screen import CashScreen
from app.core.session_manager import session_manager

@pytest.fixture(scope="function")
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(engine)

@pytest.fixture(scope="function")
def setup_users(db_session):
    admin_role = Role(name="admin")
    seller_role = Role(name="seller")
    db_session.add_all([admin_role, seller_role])
    db_session.commit()

    admin_user = User(username="admin", hashed_password=hash_password("adminpass"), role=admin_role)
    seller_user = User(username="seller", hashed_password=hash_password("sellerpass"), role=seller_role)
    db_session.add_all([admin_user, seller_user])
    db_session.commit()
    return admin_user, seller_user

def test_login_success(qtbot, db_session, setup_users):
    admin_user, _ = setup_users
    
    login_window = LoginWindow()
    login_window.db_session = db_session # Use the test session
    qtbot.addWidget(login_window)

    login_window.username_input.setText("admin")
    login_window.password_input.setText("adminpass")

    # Mock the accept_login method to prevent closing the window
    login_window.accept_login = lambda: login_window.done(QDialog.Accepted)

    # Simulate button click
    qtbot.mouseClick(login_window.findChild(QPushButton, "Iniciar Sesión"), Qt.LeftButton)

    # Check if login was successful (QMessageBox.information is shown)
    # This part is tricky with qtbot, usually you'd check the return value of exec_()
    # or signals. For simplicity, we'll check session_manager state.
    # assert qtbot.waitSignal(QMessageBox.about(login_window, "Éxito", "Bienvenido, admin!").buttonClicked)

    # Check if session is started
    assert session_manager.get_current_user() == admin_user

def test_login_failure(qtbot, db_session, setup_users):
    login_window = LoginWindow()
    login_window.db_session = db_session
    qtbot.addWidget(login_window)

    login_window.username_input.setText("admin")
    login_window.password_input.setText("wrongpass")

    # Simulate button click
    qtbot.mouseClick(login_window.findChild(QPushButton, "Iniciar Sesión"), Qt.LeftButton)

    # Check if login failed (QMessageBox.warning is shown)
    # assert qtbot.waitSignal(QMessageBox.warning(login_window, "Error de Autenticación", "Usuario o contraseña incorrectos.").buttonClicked)

    # Check if session is not started
    assert session_manager.get_current_user() is None

def test_open_cash_drawer_success(qtbot, db_session, setup_users):
    admin_user, _ = setup_users
    session_manager.start_session(admin_user) # Simulate logged in user

    cash_screen = CashScreen(db_session)
    qtbot.addWidget(cash_screen)
    cash_screen.set_mode("open_drawer")

    cash_screen.amount_input.setText("100.00")
    qtbot.mouseClick(cash_screen.findChild(QPushButton, "Abrir Caja"), Qt.LeftButton)

    # Check if cash drawer is opened
    opened_drawer = db_session.query(CashDrawer).filter_by(user_id=admin_user.id, status="open").first()
    assert opened_drawer is not None
    assert opened_drawer.opening_amount == 100.00
    assert session_manager.get_active_cash_drawer() == opened_drawer

def test_close_cash_drawer_success(qtbot, db_session, setup_users):
    admin_user, _ = setup_users
    session_manager.start_session(admin_user) # Simulate logged in user

    # Open a cash drawer first
    open_drawer = CashDrawer(user_id=admin_user.id, opening_amount=500.00, status="open")
    db_session.add(open_drawer)
    db_session.commit()
    session_manager.set_active_cash_drawer(open_drawer)

    cash_screen = CashScreen(db_session)
    qtbot.addWidget(cash_screen)
    cash_screen.set_mode("close_drawer")

    cash_screen.amount_input.setText("600.00")
    qtbot.mouseClick(cash_screen.findChild(QPushButton, "Cerrar Caja"), Qt.LeftButton)

    # Check if cash drawer is closed
    closed_drawer = db_session.query(CashDrawer).get(open_drawer.id)
    assert closed_drawer.status == "closed"
    assert closed_drawer.closing_amount == 600.00
    assert session_manager.get_active_cash_drawer() is None
