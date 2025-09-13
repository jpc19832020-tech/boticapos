from typing import Optional
from app.db.models import User, CashDrawer

class SessionManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SessionManager, cls).__new__(cls)
            cls._instance._active_user: Optional[User] = None
            cls._instance._active_cash_drawer: Optional[CashDrawer] = None
        return cls._instance

    def start_session(self, user: User, cash_drawer: Optional[CashDrawer] = None):
        """Starts a new user session."""
        self._active_user = user
        self._active_cash_drawer = cash_drawer

    def end_session(self):
        """Ends the current user session."""
        self._active_user = None
        self._active_cash_drawer = None

    def get_current_user(self) -> Optional[User]:
        """Returns the currently active user."""
        return self._active_user

    def get_active_cash_drawer(self) -> Optional[CashDrawer]:
        """Returns the currently active cash drawer."""
        return self._active_cash_drawer

    def is_session_active(self) -> bool:
        """Checks if there is an active user session."""
        return self._active_user is not None

    def set_active_cash_drawer(self, cash_drawer: CashDrawer):
        """Sets the active cash drawer for the current session."""
        self._active_cash_drawer = cash_drawer

session_manager = SessionManager()