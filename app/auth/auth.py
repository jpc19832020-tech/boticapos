import bcrypt
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.db.models import User
from app.core.config import settings

def hash_password(password: str) -> str:
    """Hashes a plain text password using bcrypt."""
    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    return hashed.decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain text password against a hashed password."""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def authenticate_user(session: Session, username: str, password: str) -> User | None:
    """Authenticates a user by username and password, handling login attempts and lockouts."""
    user = session.query(User).filter_by(username=username).first()

    if not user:
        return None

    # Check for lockout
    if user.lockout_until and user.lockout_until > datetime.now():
        return None

    if verify_password(password, user.hashed_password):
        # Successful login: reset failed attempts and lockout
        user.failed_login_attempts = 0
        user.lockout_until = None
        session.commit()
        return user
    else:
        # Failed login: increment attempts and apply lockout if limit reached
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= settings.MAX_LOGIN_ATTEMPTS:
            user.lockout_until = datetime.now() + timedelta(minutes=settings.LOCKOUT_TIME_MINUTES)
        session.commit()
        return None

def record_failed_login(user: User, session: Session):
    """Records a failed login attempt for a user."""
    user.failed_login_attempts += 1
    if user.failed_login_attempts >= settings.MAX_LOGIN_ATTEMPTS:
        user.lockout_until = datetime.now() + timedelta(minutes=settings.LOCKOUT_TIME_MINUTES)
    session.commit()

def check_lockout(user: User) -> bool:
    """Checks if a user is currently locked out."""
    return user.lockout_until and user.lockout_until > datetime.now()