"""เข้ารหัส/ถอดรหัสข้อมูลสุขภาพ (AES-GCM + PBKDF2) ให้เปิดดูได้เฉพาะคนที่มีรหัสผ่าน"""
import base64, json, os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ITER = 600_000

def _key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER)
    return kdf.derive(password.encode("utf-8"))

def encrypt(obj, password: str) -> dict:
    salt, iv = os.urandom(16), os.urandom(12)
    ct = AESGCM(_key(password, salt)).encrypt(iv, json.dumps(obj, ensure_ascii=False).encode("utf-8"), None)
    b = lambda x: base64.b64encode(x).decode()
    return {"v": 1, "iter": ITER, "salt": b(salt), "iv": b(iv), "ct": b(ct)}

def decrypt(blob: dict, password: str):
    d = lambda x: base64.b64decode(x)
    pt = AESGCM(_key(password, d(blob["salt"]))).decrypt(d(blob["iv"]), d(blob["ct"]), None)
    return json.loads(pt.decode("utf-8"))
