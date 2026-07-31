"""
Storage management module for Encrypted QR Messenger.
Manages disk paths, file saving, retrieval, and automated cleanup of expired assets.
"""

import os
import shutil
import logging
from typing import List, Tuple, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Base directories relative to application root
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE_DIR = os.path.join(BASE_DIR, "database")
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
ENCRYPTED_DIR = os.path.join(BASE_DIR, "encrypted")
GENERATED_QR_DIR = os.path.join(BASE_DIR, "generated_qr")
TEMP_DIR = os.path.join(BASE_DIR, "temp")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")


def ensure_directories_exist() -> None:
    """Creates all required project directories if they do not exist."""
    directories = [
        DATABASE_DIR,
        UPLOADS_DIR,
        ENCRYPTED_DIR,
        GENERATED_QR_DIR,
        TEMP_DIR,
        ASSETS_DIR,
        os.path.join(ASSETS_DIR, "css"),
        os.path.join(ASSETS_DIR, "icons")
    ]
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        logger.debug(f"Ensured directory exists: {directory}")


def get_encrypted_file_path(unique_id: str) -> str:
    """Returns absolute path for an encrypted payload file (.enc)."""
    return os.path.join(ENCRYPTED_DIR, f"{unique_id}.enc")


def get_qr_file_path(unique_id: str, extension: str = "png") -> str:
    """Returns absolute path for a generated QR code image."""
    return os.path.join(GENERATED_QR_DIR, f"{unique_id}.{extension}")


def save_encrypted_payload(unique_id: str, data_bytes: bytes) -> str:
    """
    Saves encrypted bytes to the encrypted storage folder.
    Returns the file path.
    """
    ensure_directories_exist()
    file_path = get_encrypted_file_path(unique_id)
    with open(file_path, "wb") as f:
        f.write(data_bytes)
    logger.info(f"Saved encrypted package to {file_path}")
    return file_path


def read_encrypted_payload(file_path: str) -> Optional[bytes]:
    """Reads encrypted payload bytes from file path."""
    if not os.path.exists(file_path):
        logger.error(f"Encrypted payload not found: {file_path}")
        return None
    with open(file_path, "rb") as f:
        return f.read()


def delete_qr_package(unique_id: str, encrypted_path: Optional[str] = None, qr_path: Optional[str] = None) -> bool:
    """
    Safely deletes the encrypted payload file and associated QR image files.
    """
    success = True
    
    # Target encrypted path
    enc_path = encrypted_path or get_encrypted_file_path(unique_id)
    if os.path.exists(enc_path):
        try:
            os.remove(enc_path)
            logger.info(f"Deleted encrypted file: {enc_path}")
        except Exception as e:
            logger.error(f"Failed to delete {enc_path}: {e}")
            success = False
            
    # Target QR path
    qr_p = qr_path or get_qr_file_path(unique_id)
    if os.path.exists(qr_p):
        try:
            os.remove(qr_p)
            logger.info(f"Deleted QR file: {qr_p}")
        except Exception as e:
            logger.error(f"Failed to delete {qr_p}: {e}")
            success = False

    # Also check potential SVG or PDF versions
    for ext in ["svg", "pdf"]:
        alt_qr = get_qr_file_path(unique_id, ext)
        if os.path.exists(alt_qr):
            try:
                os.remove(alt_qr)
            except Exception:
                pass

    return success


def get_storage_stats() -> Tuple[int, float]:
    """
    Calculates total file count and total size in MB of stored encrypted payloads.
    """
    ensure_directories_exist()
    total_files = 0
    total_size_bytes = 0
    
    if os.path.exists(ENCRYPTED_DIR):
        for root, _, files in os.walk(ENCRYPTED_DIR):
            for file in files:
                if file.endswith(".enc"):
                    total_files += 1
                    file_p = os.path.join(root, file)
                    total_size_bytes += os.path.getsize(file_p)
                    
    total_size_mb = total_size_bytes / (1024 * 1024)
    return total_files, total_size_mb


def cleanup_temp_dir() -> None:
    """Clears temporary directory contents."""
    if os.path.exists(TEMP_DIR):
        for item in os.listdir(TEMP_DIR):
            item_path = os.path.join(TEMP_DIR, item)
            try:
                if os.path.isfile(item_path) or os.path.islink(item_path):
                    os.unlink(item_path)
                elif os.path.isdir(item_path):
                    shutil.rmtree(item_path)
            except Exception as e:
                logger.error(f"Error deleting temp item {item_path}: {e}")
