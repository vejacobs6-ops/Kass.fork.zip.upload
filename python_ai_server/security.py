"""KOMMANDRA AI - security helpers (pure stdlib).

PBKDF2 password hashing, HMAC-signed session tokens, constant-time compares.
"""
import hashlib
import hmac
import secrets
import time

PBKDF2_ITERATIONS = 240_000


def hash_password(password, salt_hex=None):
    if not password or not isinstance(password, str):
        raise ValueError("Password required")
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        algo, iterations, salt_hex, hash_hex = (stored or "").split("$")
        if algo != "pbkdf2":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", (password or "").encode("utf-8"),
            bytes.fromhex(salt_hex), int(iterations))
        return hmac.compare_digest(digest.hex(), hash_hex)
    except (ValueError, TypeError):
        return False


def new_secret():
    return secrets.token_hex(32)


def new_password(length=14):
    alphabet = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def make_session_token(secret, ttl_seconds=12 * 3600):
    expiry = int(time.time()) + int(ttl_seconds)
    nonce = secrets.token_hex(8)
    message = f"{expiry}.{nonce}"
    signature = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    return f"{expiry}.{nonce}.{signature}"


def verify_session_token(token, secret):
    try:
        expiry, nonce, signature = (token or "").split(".")
        if int(expiry) < time.time():
            return False
        expected = hmac.new(
            secret.encode(), f"{expiry}.{nonce}".encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(signature, expected)
    except (ValueError, TypeError):
        return False


class LoginRateLimiter:
    """Per-IP failed-attempt tracking with lockout."""

    def __init__(self, max_attempts=5, lockout_seconds=900):
        self.max_attempts = max(1, int(max_attempts))
        self.lockout_seconds = int(lockout_seconds)
        self.failures = {}

    def is_locked(self, ip):
        record = self.failures.get(ip)
        if not record:
            return False
        count, first_failed = record
        if time.time() - first_failed > self.lockout_seconds:
            self.failures.pop(ip, None)
            return False
        return count >= self.max_attempts

    def record_failure(self, ip):
        record = self.failures.get(ip)
        if not record or time.time() - record[1] > self.lockout_seconds:
            self.failures[ip] = [1, time.time()]
        else:
            record[0] += 1

    def reset(self, ip):
        self.failures.pop(ip, None)

    def retry_after(self, ip):
        record = self.failures.get(ip)
        if not record:
            return 0
        remaining = self.lockout_seconds - (time.time() - record[1])
        return max(0, int(remaining))
