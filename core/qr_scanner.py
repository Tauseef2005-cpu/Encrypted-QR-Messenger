"""
QR Scanner module for Encrypted QR Messenger.
Decodes QR images using pyzbar with an OpenCV fallback engine,
and parses extracted URLs to retrieve the encrypted unique ID.
"""

import io
import re
import logging
from typing import Optional, Tuple
from PIL import Image
import numpy as np

logger = logging.getLogger(__name__)


def extract_unique_id_from_url(url_or_text: str) -> Optional[str]:
    """
    Parses a URL or decoded QR string to locate the unique ID parameter (?id=UUID)
    or returns raw UUID if matched directly.
    """
    if not url_or_text:
        return None

    url_or_text = url_or_text.strip()

    # Direct UUID pattern match
    uuid_pattern = r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
    match = re.search(uuid_pattern, url_or_text)
    if match:
        return match.group(0)

    # Check for ?id= parameter
    param_pattern = r'[?&]id=([^&]+)'
    param_match = re.search(param_pattern, url_or_text)
    if param_match:
        return param_match.group(1)

    return url_or_text if len(url_or_text) > 5 else None


def decode_qr_image(image_bytes: bytes) -> Tuple[Optional[str], Optional[str], str]:
    """
    Decodes QR code from raw image bytes.
    Attempts decoding using pyzbar first, then OpenCV QRCodeDetector fallback.
    
    Returns (raw_qr_text, unique_id, status_message).
    """
    try:
        pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception as e:
        logger.error(f"Invalid image file: {e}")
        return None, None, "Uploaded file is not a valid image."

    # Method 1: PyZbar
    try:
        from pyzbar.pyzbar import decode as pyzbar_decode
        decoded_objects = pyzbar_decode(pil_image)
        if decoded_objects:
            qr_data = decoded_objects[0].data.decode('utf-8')
            unique_id = extract_unique_id_from_url(qr_data)
            logger.info(f"PyZbar decoded QR code data successfully: {unique_id}")
            return qr_data, unique_id, "Successfully decoded QR code."
    except Exception as pyzbar_err:
        logger.debug(f"PyZbar decoding unavailable or failed: {pyzbar_err}")

    # Method 2: OpenCV Fallback
    try:
        import cv2
        open_cv_image = np.array(pil_image)
        open_cv_image = open_cv_image[:, :, ::-1].copy() # Convert RGB to BGR

        detector = cv2.QRCodeDetector()
        qr_data, points, _ = detector.detectAndDecode(open_cv_image)

        if qr_data:
            unique_id = extract_unique_id_from_url(qr_data)
            logger.info(f"OpenCV decoded QR code successfully: {unique_id}")
            return qr_data, unique_id, "Successfully decoded QR code via OpenCV."
    except Exception as cv_err:
        logger.error(f"OpenCV QR decoding error: {cv_err}")

    return None, None, "No valid QR code could be detected in the provided image."
