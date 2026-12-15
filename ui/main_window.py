from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QLabel, QTableWidget, QTableWidgetItem, QMessageBox, QFileDialog, QComboBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QFont
from config import BARCODE_DIR
from db.database import connect
from services.barcode_service import generate_ean13


class MainWindow(QMainWindow):
    def __init__(self, fernet=None):
        super().__init__()
        self.fernet = fernet
        self.setWindowTitle("إدارة المنتجات")
        self.resize(800, 500)


        # ###################   none varables    ####################
        self.selected_barcode = None

        # ###################   none varables    ####################

        self.barcode_in = QLineEdit()
        self.barcode_in.textChanged.connect(self.live_barcode_check)
        self.barcode_in.setPlaceholderText("الباركود (12 خانة)")

        self.name_in = QLineEdit()
        self.name_in.setPlaceholderText("اسم المنتج")

        self.price_in = QLineEdit()
        self.price_in.setPlaceholderText("السعر بالدينار")

        self.qty_in = QLineEdit()
        self.qty_in.setPlaceholderText("الكمية")
        browse_btn = QPushButton("اضافة +")
        browse_btn.setFont(QFont("Arial", 24))
        browse_btn.clicked.connect(self.browse_barcode)

        self.preview = QLabel("لم يتم اختيار صورة")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumHeight(150)

        self.info = QLabel("")
        self.search_in = QLineEdit()
        self.search_in.setPlaceholderText("بحث بالاسم أو السعر أو الكمية أو الباركود أو التاريخ YYYY-MM-DD")
        self.search_in.textChanged.connect(self.search_products)

        self.combo_Search = QComboBox()
        self.combo_Search.setFixedWidth(100)
        self.combo_Search.addItem("معلومات المنتج")
        self.combo_Search.addItem("الباركود")

        save_btn = QPushButton("حفظ")
        save_btn.clicked.connect(self.save_product)

        delete_btn = QPushButton("حذف")
        delete_btn.clicked.connect(self.delete_product)


        ####################  design css style   #######################
        self.info.setObjectName("info")
        self.preview.setObjectName("preview")
        delete_btn.setObjectName("danger")
        ####################  design css style   #######################



        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["الباركود", "الاسم", "السعر", "الكمية"])
        self.table.cellDoubleClicked.connect(self.edit_product)

        form = QHBoxLayout()
        for w in (self.barcode_in, self.name_in,
                  self.price_in, self.qty_in,
                  browse_btn,save_btn, delete_btn
                  ):
            form.addWidget(w)

        layout = QVBoxLayout()
        suf_Al_Search = QHBoxLayout()
        suf_Al_Search.addWidget(self.search_in)
        suf_Al_Search.addWidget(self.combo_Search)

        layout.addWidget(self.preview)
        layout.addLayout(suf_Al_Search)
        layout.addWidget(self.info)
        layout.addLayout(form)
        layout.addWidget(self.table)
        root = QWidget()
        root.setLayout(layout)
        self.setCentralWidget(root)
        self.load_products()

    def add_product(self):
        code = self.barcode_in.text().strip()
        name = self.name_in.text().strip()
        try:
            price = int(self.price_in.text())
            qty = int(self.qty_in.text() or 0)
        except ValueError:
            QMessageBox.warning(self, "خطأ", "السعر والكمية يجب أن يكونا أرقاماً")
            return
        if len(code) != 12 or not code.isdigit() or not name:
            QMessageBox.warning(self, "خطأ", "أدخل باركود من 12 رقماً واسماً للمنتج")
            return

        with connect() as conn:
            conn.execute(
                "INSERT INTO products (barcode, name, price_iqd, quantity) VALUES (?, ?, ?, ?)",
                (code, name, price, qty),
            )
        self.load_products()

    def browse_barcode(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "اختر صورة الباركود", str(BARCODE_DIR), "PNG (*.png)"
        )
        if not path:
            return

        # عرض الصورة
        pixmap = QPixmap(path)
        self.preview.setPixmap(pixmap.scaledToHeight(150, Qt.SmoothTransformation))

        # استخراج الرقم من اسم الملف: ean_<12 digits>.png
        code = Path(path).stem.replace("ean_", "")

        with connect() as conn:
            row = conn.execute(
                "SELECT name, price_iqd, quantity FROM products WHERE barcode = ?",
                (code,),
            ).fetchone()

        if row:
            name, price, qty = row
            self.info.setText(f"المنتج: {name} | السعر: {price} د.ع | الكمية: {qty}")
        else:
            self.info.setText("لم يُعثر على منتج بهذا الباركود")

    def save_product(self):
        code = self.barcode_in.text().strip()
        name = self.name_in.text().strip()
        try:
            price = int(self.price_in.text())
            qty = int(self.qty_in.text() or 0)
        except ValueError:
            QMessageBox.warning(self, "خطأ", "السعر والكمية يجب أن يكونا أرقاماً")
            return

        if not name or not code:
            QMessageBox.warning(self, "خطأ", "الباركود والاسم مطلوبان")
            return
        if not self.validate_barcode_field():
            return
        with connect() as conn:
            if self.selected_barcode is None:
                exists = conn.execute(
                    "SELECT 1 FROM products WHERE barcode = ?", (code,)
                ).fetchone()
                if exists:
                    QMessageBox.warning(self, "خطأ", "هذا الباركود موجود مسبقاً")
                    return
                conn.execute(
                    "INSERT INTO products (barcode, name, price_iqd, quantity) VALUES (?, ?, ?, ?)",
                    (code, name, price, qty),
                )
                generate_ean13(code)
            else:
                conn.execute(
                    "UPDATE products SET barcode=?, name=?, price_iqd=?, quantity=? WHERE barcode=?",
                    (code, name, price, qty, self.selected_barcode),
                )
        self.clear_form()
        self.load_products()

    def edit_product(self, row, column):
        self.selected_barcode = self.table.item(row, 0).text()
        self.barcode_in.setText(self.table.item(row, 0).text())
        self.name_in.setText(self.table.item(row, 1).text())
        self.price_in.setText(self.table.item(row, 2).text())
        self.qty_in.setText(self.table.item(row, 3).text())

    def delete_product(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "تنبيه", "اختر منتجاً من الجدول أولاً")
            return
        code = self.table.item(row, 0).text()
        answer = QMessageBox.question(self, "تأكيد", "هل تريد حذف هذا المنتج؟")
        if answer != QMessageBox.Yes:
            return
        with connect() as conn:
            conn.execute("DELETE FROM products WHERE barcode = ?", (code,))
        self.clear_form()
        self.load_products()

    def search_products(self):
        text = self.search_in.text().strip()
        search_type = self.cobo_Search.currentIndex()
        like = f"%{text}%"

        with connect() as conn:
            if search_type == 0:
                rows = conn.execute(
                    """
                    SELECT barcode, name, price_iqd, quantity
                    FROM products
                    WHERE name LIKE ?
                       OR barcode LIKE ?
                       OR CAST(price_iqd AS TEXT) LIKE ?
                       OR CAST(quantity AS TEXT) LIKE ?
                       OR date(created_at) LIKE ?
                    """,
                    (like, like, like, like, like),
                ).fetchall()
            else:
                # البحث بالباركود: تطابق كامل إذا أُدخل 12 خانة، وإلا تطابق جزئي
                rows = conn.execute(
                    """
                    SELECT barcode, name, price_iqd, quantity
                    FROM products
                    WHERE barcode = ? OR barcode LIKE ?
                    """,
                    (text, like),
                ).fetchall()

        self.show_rows(rows)



    def clear_form(self):
        self.selected_barcode = None
        for field in (self.barcode_in, self.name_in, self.price_in, self.qty_in):
            field.clear()

    def show_rows(self, rows):
        self.table.setRowCount(0)
        for r, row in enumerate(rows):
            self.table.insertRow(r)
            for c, val in enumerate(row):
                self.table.setItem(r, c, QTableWidgetItem(str(val)))


    def validate_barcode_field(self) -> bool:
        code = self.barcode_in.text().strip()
        is_valid = len(code) == 12 and code.isdigit()

        if is_valid:
            self.barcode_in.setStyleSheet("")  # إزالة اللون الأحمر
        else:
            self.barcode_in.setStyleSheet("border: 2px solid red;")
            QMessageBox.warning(self, "خطأ", "الباركود يجب أن يكون 12 رقماً بالضبط")
        return is_valid

    def live_barcode_check(self, text):
        text = text.strip()
        if not text or (len(text) == 12 and text.isdigit()):
            self.barcode_in.setStyleSheet("")
        else:
            self.barcode_in.setStyleSheet("border: 2px solid red;")


    def load_products(self):
        self.table.setRowCount(0)
        with connect() as conn:
            rows = conn.execute("SELECT barcode, name, price_iqd, quantity FROM products").fetchall()
        for r, row in enumerate(rows):
            self.table.insertRow(r)
            for c, val in enumerate(row):
                self.table.setItem(r, c, QTableWidgetItem(str(val)))