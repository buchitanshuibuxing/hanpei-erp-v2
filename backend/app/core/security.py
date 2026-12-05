"""密码哈希（PBKDF2，零额外依赖）与 JWT 令牌。"""
import hashlib
import hmac
import os
import time

import jwt

from app.config import settings

ALGO = "HS256"


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return salt.hex() + "$" + dk.hex()


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, dk_hex = stored.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
        return hmac.compare_digest(dk.hex(), dk_hex)
    except Exception:
        return False


def create_access_token(user_id: int, username: str) -> str:
    payload = {
        "sub": str(user_id),
        "username": username,
        "exp": int(time.time()) + settings.token_expire_minutes * 60,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGO)


def create_portal_token(customer_id: int, username: str) -> str:
    """客户门户令牌：scope=portal，仅开放只读接口。"""
    from datetime import datetime, timedelta

    payload = {
        "sub": f"portal:{username}",
        "cid": customer_id,
        "scope": "portal",
        "exp": datetime.utcnow() + timedelta(days=7),
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_token(token: str) -> dict:
    return jwt.decode(token, settings.secret_key, algorithms=[ALGO])
