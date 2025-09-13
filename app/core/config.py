import os
from pydantic_settings import BaseSettings, SettingsConfigDict

# Get APPDATA path for Windows
APPDATA_PATH = os.environ.get('APPDATA')
BASE_APP_DATA_DIR = os.path.join(APPDATA_PATH, "POSBotica") if APPDATA_PATH else "POSBotica_Data"

# Ensure the base data directory exists
os.makedirs(BASE_APP_DATA_DIR, exist_ok=True)

class Settings(BaseSettings):
    DATABASE_URL: str = f"sqlite:///{os.path.join(BASE_APP_DATA_DIR, 'pos_botica.db')}"
    PRINTER_80MM_NAME: str = "POS_Printer"
    PRINTER_A4_NAME: str = "A4_Printer"
    MAX_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_TIME_MINUTES: int = 30
    BOTICA_NAME: str = "Mi Botica"
    BOTICA_RUC: str = "20123456789"
    BOTICA_ADDRESS: str = "Av. Principal 123, Ciudad"
    BOTICA_PHONE: str = "987654321"
    MAX_DISCOUNT_PERCENTAGE_SELLER: float = 0.10
    EXPIRATION_ALERT_DAYS: int = 30
    DEFAULT_MINIMUM_STOCK: int = 10
    BASE_DATA_DIR: str = BASE_APP_DATA_DIR # New setting for base data directory

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()