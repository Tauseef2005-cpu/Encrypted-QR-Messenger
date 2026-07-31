"""
Validation utility module for Encrypted QR Messenger.
Validates file extensions, size limits, passwords, and QR status/expiration dates.
"""

import os
from datetime import datetime
from typing import List, Tuple, Dict, Any, Optional

# Supported file extensions grouped by category
ALLOWED_EXTENSIONS = {
    'text': ['.txt'],
    'image': ['.png', '.jpg', '.jpeg', '.webp', '.gif'],
    'pdf': ['.pdf'],
    'doc': ['.docx', '.xlsx', '.pptx'],
    'archive': ['.zip', '.rar'],
    'video': ['.mp4', '.avi', '.mov'],
    'audio': ['.mp3', '.wav']
}

# Flattened set of all allowed extensions
ALL_ALLOWED_EXTENSIONS = {ext for exts in ALLOWED_EXTENSIONS.values() for ext in exts}

# Maximum aggregate file upload limit (e.g. 50 MB)
MAX_TOTAL_UPLOAD_SIZE_MB = 50.0


def is_allowed_file(filename: str) -> bool:
    """Checks if file extension is supported."""
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALL_ALLOWED_EXTENSIONS


def get_file_category(filename: str) -> str:
    """Returns category of file based on extension."""
    ext = os.path.splitext(filename)[1].lower()
    for cat, exts in ALLOWED_EXTENSIONS.items():
        if ext in exts:
            return cat
    return 'other'


def validate_password_strength(password: str, confirm_password: Optional[str] = None) -> Tuple[bool, str]:
    """
    Validates password requirements.
    Must be at least 6 characters and match confirmation if provided.
    """
    if not password or len(password.strip()) < 6:
        return False, "Password must be at least 6 characters long."
    
    if confirm_password is not None and password != confirm_password:
        return False, "Passwords do not match."
        
    return True, "Password valid."


def validate_file_list(uploaded_files: List[Any]) -> Tuple[bool, str, float]:
    """
    Validates a list of uploaded Streamlit files for allowed extensions and total size limit.
    Returns (is_valid, error_message, total_size_mb).
    """
    if not uploaded_files:
        return True, "", 0.0

    total_bytes = 0
    for file in uploaded_files:
        if not is_allowed_file(file.name):
            return False, f"File format '{file.name}' is not supported.", 0.0
        total_bytes += file.size

    total_mb = total_bytes / (1024 * 1024)
    if total_mb > MAX_TOTAL_UPLOAD_SIZE_MB:
        return False, f"Total upload size ({total_mb:.1f} MB) exceeds maximum limit of {MAX_TOTAL_UPLOAD_SIZE_MB} MB.", total_mb

    return True, "", total_mb


def is_qr_expired(expires_at_str: Optional[str]) -> bool:
    """Checks whether an expiration ISO datetime string has passed."""
    if not expires_at_str:
        return False
    try:
        expires_at = datetime.fromisoformat(expires_at_str)
        return datetime.now() > expires_at
    except Exception:
        return False


def check_qr_accessibility(qr_record: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Checks if a QR record can be accessed based on status, expiration, and download/view limits.
    Returns (is_accessible, reason_message).
    """
    if not qr_record:
        return False, "QR Code not found."

    status = qr_record.get("status", "active")
    if status in ["expired", "deleted", "burned"]:
        return False, f"This QR Code has been {status} and is no longer accessible."

    # Check expiration date
    expires_at = qr_record.get("expires_at")
    if is_qr_expired(expires_at):
        return False, "This QR Code has expired."

    # Check max views
    max_views = qr_record.get("max_views")
    view_count = qr_record.get("view_count", 0)
    if max_views is not None and max_views > 0 and view_count >= max_views:
        return False, f"Maximum view limit ({max_views}) has been reached."

    # Check max downloads
    max_downloads = qr_record.get("max_downloads")
    download_count = qr_record.get("download_count", 0)
    if max_downloads is not None and max_downloads > 0 and download_count >= max_downloads:
        return False, f"Maximum download limit ({max_downloads}) has been reached."

    return True, "Accessible."
