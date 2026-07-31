"""
Automated unit & integration test suite for Encrypted QR Messenger.
Runs cryptographic round-trip verification, DB operations, QR generation, and file storage checks.
"""

import os
import uuid
import unittest
from datetime import datetime

from core.storage import ensure_directories_exist, save_encrypted_payload, read_encrypted_payload, delete_qr_package
from core.database import (
    init_db, insert_qr_code, get_qr_code_by_id, increment_view_count,
    log_access_event, get_dashboard_analytics, delete_qr_code_record
)
from core.encryption import encrypt_payload_package
from core.decryption import decrypt_payload_package
from core.auth import verify_password
from core.qr_generator import save_qr_code, export_qr_to_svg, export_qr_to_pdf
from core.validators import validate_password_strength, is_allowed_file


class TestEncryptedQRMessenger(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        ensure_directories_exist()
        init_db()

    def test_01_password_validation(self):
        valid, msg = validate_password_strength("SecretPass123", "SecretPass123")
        self.assertTrue(valid)

        invalid, msg = validate_password_strength("123", "123")
        self.assertFalse(invalid)

        mismatch, msg = validate_password_strength("Password1", "Password2")
        self.assertFalse(mismatch)

    def test_02_crypto_roundtrip(self):
        secret_text = "CONFIDENTIAL: API Key = sk-live-9923847293847"
        files = [
            ("test_doc.txt", b"Hello, world! Binary payload sample."),
            ("sample_image.png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR...")
        ]
        password = "MasterPassword2026!"

        # Encrypt
        enc_bytes, salt_hex, auth_hash = encrypt_payload_package(secret_text, files, password)
        self.assertIsInstance(enc_bytes, bytes)
        self.assertTrue(len(salt_hex) > 0)
        self.assertTrue(len(auth_hash) > 0)

        # Test auth check
        self.assertTrue(verify_password(password, salt_hex, auth_hash))
        self.assertFalse(verify_password("WrongPassword!", salt_hex, auth_hash))

        # Decrypt with correct password
        success, dec_text, dec_files, err = decrypt_payload_package(enc_bytes, salt_hex, password)
        self.assertTrue(success)
        self.assertEqual(dec_text, secret_text)
        self.assertEqual(len(dec_files), 2)
        self.assertEqual(dec_files["test_doc.txt"], b"Hello, world! Binary payload sample.")

        # Decrypt with wrong password
        fail_success, _, _, _ = decrypt_payload_package(enc_bytes, salt_hex, "WrongPass123!")
        self.assertFalse(fail_success)

    def test_03_database_and_storage_lifecycle(self):
        unique_id = str(uuid.uuid4())
        secret_text = "Vault Test Payload"
        password = "TestPassword123"

        enc_bytes, salt_hex, auth_hash = encrypt_payload_package(secret_text, [], password)
        enc_path = save_encrypted_payload(unique_id, enc_bytes)
        self.assertTrue(os.path.exists(enc_path))

        # QR generation
        qr_path = save_qr_code(unique_id, f"http://localhost:8501/?id={unique_id}")
        self.assertTrue(os.path.exists(qr_path))

        # DB Insertion
        qr_data = {
            "unique_id": unique_id,
            "title": "Unit Test Title",
            "description": "Unit Test Description",
            "created_at": datetime.now().isoformat(),
            "salt": salt_hex,
            "auth_hash": auth_hash,
            "encrypted_data_path": enc_path,
            "qr_code_path": qr_path,
            "status": "active"
        }
        insert_qr_code(qr_data)

        # Retrieve
        record = get_qr_code_by_id(unique_id)
        self.assertIsNotNone(record)
        self.assertEqual(record["title"], "Unit Test Title")

        # Increment view & log access
        new_views = increment_view_count(unique_id)
        self.assertEqual(new_views, 1)
        log_access_event(unique_id, "view")

        # Analytics
        analytics = get_dashboard_analytics()
        self.assertTrue(analytics["total_qrs"] >= 1)

        # Delete & Cleanup
        delete_qr_package(unique_id, enc_path, qr_path)
        delete_qr_code_record(unique_id)
        self.assertIsNone(get_qr_code_by_id(unique_id))

    def test_04_qr_export_formats(self):
        svg_output = export_qr_to_svg("http://localhost:8501/?id=test")
        self.assertIn("<svg", svg_output)

        pdf_output = export_qr_to_pdf("Test Title", "test-uuid", "http://localhost:8501/?id=test")
        self.assertTrue(len(pdf_output) > 100)


if __name__ == '__main__':
    unittest.main()
