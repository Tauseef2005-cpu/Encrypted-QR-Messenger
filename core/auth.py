"""
Authentication and password verification module for Encrypted QR Messenger.
Provides secure hashing and salt generation to verify passwords without storing plaintext secrets.
"""

import os
import hashlib
import secrets
from typing import Tuple


def generate_salt(length: int = 16) -> bytes:
    """Generates a cryptographically secure random salt."""
    return os.urandom(length)


def hash_password_with_salt(password: str, salt: bytes) -> str:
    """
    Computes SHA-256 hash of password combined with salt.
    Returns hex string representation of the hash.
    """
    hasher = hashlib.sha256()
    hasher.update(salt)
    hasher.update(password.encode('utf-8'))
    return hasher.hexdigest()


def create_auth_token(password: str) -> Tuple[str, str]:
    """
    Creates a random salt (hex) and the derived authentication hash.
    Returns (salt_hex, auth_hash_hex).
    """
    salt_bytes = generate_salt(16)
    salt_hex = salt_bytes.hex()
    auth_hash = hash_password_with_salt(password, salt_bytes)
    return salt_hex, auth_hash


def verify_password(password: str, salt_hex: str, expected_auth_hash: str) -> bool:
    """
    Verifies if candidate password matches stored salt and auth hash using constant-time comparison.
    """
    try:
        salt_bytes = bytes.fromhex(salt_hex)
        candidate_hash = hash_password_with_salt(password, salt_bytes)
        return secrets.compare_digest(candidate_hash, expected_auth_hash)
    except Exception:
        return False
