import zipfile
import os
import datetime
import shutil
from app.core.config import settings
from app.core.logging import logger

def create_backup(backup_dir: str = None):
    """Creates a zip backup of the SQLite database."""
    if backup_dir is None:
        backup_dir = os.path.join(settings.BASE_DATA_DIR, "backups")

    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)

    db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    if not os.path.exists(db_path):
        logger.error(f"Database file not found at {db_path}")
        return None

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_filename = os.path.join(backup_dir, f"pos_botica_backup_{timestamp}.zip")

    try:
        with zipfile.ZipFile(backup_filename, 'w', zipfile.Z_DEFLATED) as zipf:
            zipf.write(db_path, os.path.basename(db_path))
        logger.info(f"Backup created successfully: {backup_filename}")
        return backup_filename
    except Exception as e:
        logger.error(f"Error creating backup: {e}")
        return None

def restore_backup(backup_file_path: str):
    """Restores the SQLite database from a zip backup."""
    if not os.path.exists(backup_file_path):
        logger.error(f"Backup file not found at {backup_file_path}")
        return False

    db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    db_dir = os.path.dirname(db_path)
    db_filename = os.path.basename(db_path)

    try:
        # Close existing database connections if any (important for SQLite)
        # This might require restarting the application or handling sessions carefully
        # For now, assume application is not actively using the DB during restore

        # Extract the database file from the zip
        with zipfile.ZipFile(backup_file_path, 'r') as zipf:
            # Find the database file within the zip (assuming it's the only file or has a specific name)
            db_files_in_zip = [f for f in zipf.namelist() if f == db_filename]
            if not db_files_in_zip:
                logger.error(f"Database file '{db_filename}' not found inside the backup zip.")
                return False
            
            # Extract to a temporary location first
            temp_extract_path = os.path.join(db_dir, "temp_restore_db")
            os.makedirs(temp_extract_path, exist_ok=True) # Ensure temp dir exists
            zipf.extract(db_files_in_zip[0], temp_extract_path)
            extracted_db_path = os.path.join(temp_extract_path, db_files_in_zip[0])

            # Replace the current database file
            if os.path.exists(db_path):
                os.remove(db_path)
            shutil.move(extracted_db_path, db_path)
            
            # Clean up temporary directory
            shutil.rmtree(temp_extract_path)

        logger.info(f"Database restored successfully from {backup_file_path}")
        return True
    except Exception as e:
        logger.error(f"Error restoring backup: {e}")
        return False
