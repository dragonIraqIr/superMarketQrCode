import os
import sqlite3
from datetime import datetime
from pathlib import Path
from config import DB_PATH, BACKUP_DIR

import os
from services.crypto_service import encrypt_file

def backup_encrypted(fernet) -> Path:
    plain = backup_db()                      # الدالة الموجودة لديك
    encrypted = plain.with_suffix(".db.enc")
    encrypt_file(plain, encrypted, fernet)
    os.remove(plain)                         # لا تُبقِ نسخة غير مشفرة
    return encrypted

def backup_db() -> Path:
    BACKUP_DIR.mkdir(exist_ok=True)
    name = datetime.now().strftime("store_%Y%m%d_%H%M%S.db")
    dst = BACKUP_DIR / name

    src_conn = sqlite3.connect(DB_PATH)
    dst_conn = sqlite3.connect(dst)
    try:
        src_conn.backup(dst_conn)   # نسخ آمن حتى مع فتح قاعدة البيانات
    finally:
        dst_conn.close()
        src_conn.close()

    # تحقق من سلامة النسخة قبل الاعتماد عليها
    check_conn = sqlite3.connect(dst)
    try:
        result = check_conn.execute("PRAGMA integrity_check;").fetchone()[0]
    finally:
        check_conn.close()

    if result != "ok":
        raise RuntimeError(f"النسخة الاحتياطية تالفة: {dst}")

    return dst



def cleanup_old_backups(keep_hourly: int, keep_daily: int) -> None:
    files = sorted(BACKUP_DIR.glob("store_*.db"), reverse=True)
    for old in files[keep_hourly:]:
        # احتفظ بنسخة واحدة يومياً لآخر فترة
        if old.name[6:14] and old.name[6:14] != "":
            pass  # تبسيط: يمكن تطوير منطق اليومي لاحقاً
    for old in files[keep_hourly + keep_daily:]:
        old.unlink(missing_ok=True)