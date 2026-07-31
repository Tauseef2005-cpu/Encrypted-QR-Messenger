"""
Core encryption module for Encrypted QR Messenger.
Uses PBKDF2-HMAC-SHA256 key derivation (100,000 iterations) and Fernet (AES-256 key base)
to encrypt secret messages and attached multi-format files.
"""

import json
import base64
import logging
from typing import Dict, Any, List, Tuple, Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from core.auth import create_auth_token, generate_salt

logger = logging.getLogger(__name__)


def derive_key_from_password(password: str, salt: bytes) -> bytes:
    """
    Derives a 32-byte (256-bit) Fernet-compatible encryption key using PBKDF2-HMAC-SHA256
    with 100,000 iterations.
    """
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000
    )
    key_bytes = kdf.derive(password.encode('utf-8'))
    return base64.urlsafe_b64encode(key_bytes)


def pack_payload(secret_text: str, files: List[Tuple[str, bytes]]) -> bytes:
    """
    Packs secret text and attached file binaries into a JSON structure,
    encoding file contents in base64.
    Returns UTF-8 bytes of the packed JSON.
    """
    encoded_files = {}
    for filename, content_bytes in files:
        encoded_files[filename] = base64.b64encode(content_bytes).decode('utf-8')

    payload_dict = {
        "text": secret_text,
        "files": encoded_files,
        "file_count": len(files)
    }
    return json.dumps(payload_dict).encode('utf-8')


def encrypt_payload_package(
    secret_text: str,
    files: List[Tuple[str, bytes]],
    password: str
) -> Tuple[bytes, str, str]:
    """
    High-level encryption pipeline.
    1. Generates salt and auth verification hash.
    2. Derives AES key using PBKDF2.
    3. Serializes payload bundle.
    4. Encrypts payload with derived key.
    
    Returns (encrypted_bytes, salt_hex, auth_hash).
    """
    # Generate salt and auth hash for password validation checks
    salt_hex, auth_hash = create_auth_token(password)
    salt_bytes = bytes.fromhex(salt_hex)

    # Derive symmetric key
    key = derive_key_from_password(password, salt_bytes)
    fernet = Fernet(key)

    # Pack payload
    plaintext_bytes = pack_payload(secret_text, files)

    # Encrypt
    encrypted_bytes = fernet.encrypt(plaintext_bytes)
    logger.info("Successfully encrypted secret payload bundle.")

    return encrypted_bytes, salt_hex, auth_hash
