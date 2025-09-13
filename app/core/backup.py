import os
import zipfile
from datetime import datetime

from app.core.config import settings


def backup_database() -> str:
    db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    if db_path.startswith('/') or (':' in db_path):
        src = db_path
    else:
        src = os.path.abspath(db_path)

    backups_dir = os.path.join(settings.BASE_DATA_DIR, "backups")
    os.makedirs(backups_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_path = os.path.join(backups_dir, f"backup_{ts}.zip")
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.write(src, arcname=os.path.basename(src))
    return zip_path


def restore_database(zip_path: str) -> str:
    """Extracts the DB from a backup zip and replaces the current DB.

    Returns the restored DB absolute path. Caller should restart the app.
    """
    db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    if not os.path.isabs(db_path):
        db_path = os.path.abspath(db_path)

    if not os.path.exists(zip_path):
        raise FileNotFoundError(zip_path)

    with zipfile.ZipFile(zip_path, 'r') as zf:
        # assume single DB file inside
        members = [m for m in zf.namelist() if m.lower().endswith('.db')]
        if not members:
            raise ValueError("Backup no contiene archivo .db")
        tmp_dir = os.path.dirname(db_path)
        extract_to = os.path.join(tmp_dir, members[0])
        zf.extract(members[0], tmp_dir)
        # backup current db
        if os.path.exists(db_path):
            bak = db_path + '.bak'
            try:
                if os.path.exists(bak):
                    os.remove(bak)
            except Exception:
                pass
            os.replace(db_path, bak)
        os.replace(extract_to, db_path)
    return db_path
