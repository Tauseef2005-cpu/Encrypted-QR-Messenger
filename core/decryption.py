"""
Core decryption module for Encrypted QR Messenger.
Re-derives symmetric key using PBKDF2 salt and password, decrypts payload,
and unpacks secret text and attached file binaries.
"""

import json
import base64
import logging
from typing import Dict, Any, Tuple, Optional
from cryptography.fernet import Fernet, InvalidToken

from core.encryption import derive_key_from_password

logger = logging.getLogger(__name__)


def unpack_payload(plaintext_bytes: bytes) -> Tuple[str, Dict[str, bytes]]:
    """
    Parses JSON payload bytes and reconstructs secret text and binary files dict.
    Returns (secret_text, {filename: binary_bytes}).
    """
    payload_dict = json.loads(plaintext_bytes.decode('utf-8'))
    secret_text = payload_dict.get("text", "")
    encoded_files = payload_dict.get("files", {})

    files_dict = {}
    for filename, b64_str in encoded_files.items():
        files_dict[filename] = base64.b64decode(b64_str.encode('utf-8'))

    return secret_text, files_dict


def decrypt_payload_package(
    encrypted_bytes: bytes,
    salt_hex: str,
    password: str
) -> Tuple[bool, str, Dict[str, bytes], str]:
    """
    High-level decryption pipeline.
    1. Re-derives key from password and salt.
    2. Attempts Fernet decryption.
    3. Unpacks text message and files.
    
    Returns (success, secret_text, files_dict, error_message).
    """
    try:
        salt_bytes = bytes.fromhex(salt_hex)
        key = derive_key_from_password(password, salt_bytes)
        fernet = Fernet(key)

        plaintext_bytes = fernet.decrypt(encrypted_bytes)
        secret_text, files_dict = unpack_payload(plaintext_bytes)

        logger.info("Successfully decrypted secret payload package.")
        return True, secret_text, files_dict, ""

    except InvalidToken:
        logger.warning("Decryption failed: Incorrect password or invalid cipher token.")
        return False, "", {}, "Incorrect password or corrupted encryption token."
    except Exception as e:
        logger.error(f"Decryption error: {e}")
        return False, "", {}, f"Decryption error: {str(e)}"
