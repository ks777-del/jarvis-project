import base64
import hashlib
import os
import uuid

from cryptography.fernet import Fernet


_SALT = b"jarvis-machine-bound-v1"
_PROTECTED_EXTENSIONS = {".json", ".env", ".txt", ".cfg", ".ini"}


def _fernet():
    machine_token = f"{uuid.getnode()}".encode("utf-8")
    key = hashlib.sha256(machine_token + _SALT).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def _encrypted_path(path):
    return f"{path}.enc"


def _should_protect(path):
    filename = os.path.basename(path).lower()
    if filename.endswith(".py"):
        return False
    if os.path.splitext(filename)[1] in _PROTECTED_EXTENSIONS:
        return True
    return "generated" in path.lower()


def encrypt_file(path):
    target = str(path or "").strip()
    if not target or not os.path.exists(target) or not _should_protect(target):
        return False

    try:
        with open(target, "rb") as f:
            payload = f.read()
        token = _fernet().encrypt(payload)
        with open(_encrypted_path(target), "wb") as f:
            f.write(token)
        os.remove(target)
        return True
    except Exception:
        return False


def decrypt_file(path):
    target = str(path or "").strip()
    if not target:
        return True

    encrypted = _encrypted_path(target)
    if os.path.exists(target):
        return True
    if not os.path.exists(encrypted):
        return True

    try:
        with open(encrypted, "rb") as f:
            token = f.read()
        payload = _fernet().decrypt(token)
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "wb") as f:
            f.write(payload)
        os.remove(encrypted)
        return True
    except Exception:
        return False
