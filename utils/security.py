import os, hashlib, hmac, secrets, base64

ITERATIONS = 120_000
KEY_LEN = 32

def create_password_hash(password: str):
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, ITERATIONS, dklen=KEY_LEN)
    return base64.b64encode(dk).decode('utf-8'), salt

def verify_password(password: str, stored_hash_b64: str, salt: bytes) -> bool:
    dk = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, ITERATIONS, dklen=KEY_LEN)
    return hmac.compare_digest(base64.b64encode(dk).decode('utf-8'), stored_hash_b64)
