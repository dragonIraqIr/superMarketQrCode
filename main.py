import sys
from PySide6.QtWidgets import QApplication, QInputDialog, QLineEdit, QMessageBox
from PySide6.QtCore import Qt

from db.database import init_db
from services.crypto_service import is_password_set, setup_password, unlock
from ui.main_window import MainWindow
from pathlib import Path


def ask_password(app, first_time: bool) -> str | None:
    title = "إنشاء كلمة مرور" if first_time else "كلمة المرور"
    text, ok = QInputDialog.getText(None, title, "أدخل كلمة المرور:", QLineEdit.Password)
    return text if ok and text else None


if __name__ == "__main__":
    app = QApplication(sys.argv)

    style_path = Path(__file__).parent / "ui" / "style.qss"
    app.setStyleSheet(style_path.read_text(encoding="utf-8"))
    app.setLayoutDirection(Qt.RightToLeft)

    first_time = not is_password_set()
    fernet = None

    if first_time:
        pwd = ask_password(app, first_time=True)
        if not pwd:
            sys.exit(0)
        setup_password(pwd)
        fernet = unlock(pwd)
    else:
        for _ in range(3):  # ثلاث محاولات فقط
            pwd = ask_password(app, first_time=False)
            if not pwd:
                sys.exit(0)
            fernet = unlock(pwd)
            if fernet:
                break
            QMessageBox.warning(None, "خطأ", "كلمة المرور خاطئة")
        else:
            sys.exit(0)

    init_db()
    win = MainWindow(fernet)   # نمرر المفتاح للنافذة لاستخدامه في النسخ
    win.show()
    sys.exit(app.exec())