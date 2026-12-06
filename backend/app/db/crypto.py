import base64
import hashlib
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def generate_case_price_key() -> str:
    return Fernet.generate_key().decode("ascii")


def encrypt_price(amount_inr: int, key_str: str) -> str:
    f = Fernet(key_str.encode("ascii"))
    return f.encrypt(str(amount_inr).encode("utf-8")).decode("ascii")


def decrypt_price(token: str, key_str: str) -> int:
    f = Fernet(key_str.encode("ascii"))
    return int(f.decrypt(token.encode("ascii")).decode("utf-8"))


def generate_ed25519_keypair() -> tuple[str, str]:
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key()
    priv_pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("ascii")
    pub_pem = pub.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")
    return priv_pem, pub_pem


def sign_with_software_key(payload: str, priv_pem: str) -> str:
    priv = serialization.load_pem_private_key(priv_pem.encode("ascii"), password=None)
    sig = priv.sign(payload.encode("utf-8"))
    return base64.b64encode(sig).decode("ascii")


def normalize_ts(dt) -> str:
    if hasattr(dt, "replace"):
        return dt.replace(tzinfo=None, microsecond=0).isoformat()
    return str(dt).split("+")[0].split(".")[0]


def compute_note_hash(prev_hash: str, note_no: int, author_appointment: str, text: str, signed_at_iso) -> str:
    ts = normalize_ts(signed_at_iso)
    raw = f"{prev_hash}|{note_no}|{author_appointment}|{text}|{ts}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def compute_log_hash(prev_hash: str, seq: int, time_str: str, appointment: str, action: str, obj: str, result: str) -> str:
    raw = f"{prev_hash}|{seq}|{time_str}|{appointment}|{action}|{obj}|{result}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def file_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
