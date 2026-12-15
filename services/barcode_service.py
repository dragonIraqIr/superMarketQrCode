import barcode
from barcode.writer import ImageWriter
from config import BARCODE_DIR

BARCODE_DIR.mkdir(exist_ok=True)

def generate_ean13(code12: str) -> str:
    """يُرجع الباركود كاملاً (13 خانة) ويحفظ صورته."""
    ean = barcode.get("ean13", code12, writer=ImageWriter())
    path = ean.save(str(BARCODE_DIR / f"ean_{code12}"))
    return str(path)