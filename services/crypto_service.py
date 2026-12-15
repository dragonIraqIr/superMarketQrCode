import base64
import hashlib
import json
import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from config import BASE_DIR

SECURITY_FILE = BASE_DIR / "security.json"   # يحفظ الملح والبصمة فقط
SCRYPT_PARAMS = dict(n=2**14, r=8, p=1, dklen=32)


def _derive_raw_key(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, **SCRYPT_PARAMS)


def is_password_set() -> bool:
    return SECURITY_FILE.exists()


def setup_password(password: str) -> None:
    """يُستدعى مرة واحدة عند أول تشغيل."""
    salt = os.urandom(16)
    raw = _derive_raw_key(password, salt)
    data = {
        "salt": base64.b64encode(salt).decode(),
        "verifier": hashlib.sha256(raw).hexdigest(),  # بصمة للتحقق فقط
    }
    SECURITY_FILE.write_text(json.dumps(data), encoding="utf-8")


def unlock(password: str) -> Fernet | None:
    """يتحقق من كلمة المرور ويُرجع كائن التشفير، أو None إذا كانت خاطئة."""
    data = json.loads(SECURITY_FILE.read_text(encoding="utf-8"))
    salt = base64.b64decode(data["salt"])
    raw = _derive_raw_key(password, salt)

    if hashlib.sha256(raw).hexdigest() != data["verifier"]:
        return None

    return Fernet(base64.urlsafe_b64encode(raw))


def encrypt_file(src: Path, dst: Path, fernet: Fernet) -> None:
    dst.write_bytes(fernet.encrypt(src.read_bytes()))


def decrypt_file(src: Path, dst: Path, fernet: Fernet) -> None:
    try:
        dst.write_bytes(fernet.decrypt(src.read_bytes()))
    except InvalidToken:
        raise ValueError("كلمة المرور خاطئة أو الملف تالف")