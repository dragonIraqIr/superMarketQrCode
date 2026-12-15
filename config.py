from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "store.db"
BACKUP_DIR = BASE_DIR / "backups"
BACKUP_KEEP_HOURLY = 48      # احتفظ بآخر 48 نسخة ساعية
BACKUP_KEEP_DAILY = 30       # ثم نسخة يومية لآخر 30 يوماً
BARCODE_DIR = BASE_DIR / "barcodes"