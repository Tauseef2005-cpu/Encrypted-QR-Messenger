"""
Scan & Decrypt QR Code Page
3-Stage User Experience:
1. Scan / Input QR Code (if no ID set)
2. Password Authentication Screen (for scanned QR package)
3. Decrypted Secret Message Screen (after entering correct password)
"""

import os
import streamlit as st
from datetime import datetime

from core.storage import ensure_directories_exist, read_encrypted_payload, delete_qr_package
from core.database import (
    get_qr_code_by_id, increment_view_count, increment_download_count,
    log_access_event, update_qr_status, init_db
)
from core.decryption import decrypt_payload_package
from core.qr_scanner import decode_qr_image, extract_unique_id_from_url
from core.validators import check_qr_accessibility, get_file_category
from core.utils import load_css, format_datetime, format_bytes, create_zip_from_files

# Page configuration
st.set_page_config(
    page_title="Scan & Decrypt QR - Encrypted QR Messenger",
    page_icon="📷",
    layout="wide"
)

ensure_directories_exist()
init_db()
load_css()

st.markdown("""
<div class="cyber-hero-container">
    <div class="cyber-title">📷 SCAN & DECRYPT QR</div>
    <div class="cyber-tagline">Unlock confidential text messages and attached files with your decryption password</div>
</div>
""", unsafe_allow_html=True)

# Detect URL query parameter or session state target_id
query_id = st.query_params.get("id")
session_id = st.session_state.get("target_id")
target_id = query_id if query_id else session_id

if target_id:
    st.session_state["target_id"] = target_id

# =========================================================
# STAGE 1: SCANNER / INPUT SCREEN (If no package ID selected)
# =========================================================
if not target_id:
    st.markdown("### 🔍 Select or Scan QR Package")
    tab_scan, tab_upload, tab_manual = st.tabs(["📷 Camera Scanner", "🖼 Upload QR Image", "🔑 Manual ID Input"])

    with tab_scan:
        camera_file = st.camera_input("Scan QR code using device camera")
        if camera_file:
            cam_bytes = camera_file.read()
            raw_text, scanned_id, msg = decode_qr_image(cam_bytes)
            if scanned_id:
                st.session_state["target_id"] = scanned_id
                st.success(f"Detected QR Reference: `{scanned_id}`")
                st.rerun()
            else:
                st.error(f"❌ {msg}")

    with tab_upload:
        uploaded_qr_file = st.file_uploader("Upload QR Code Image (PNG, JPG, WEBP)", type=["png", "jpg", "jpeg", "webp"])
        if uploaded_qr_file:
            qr_bytes = uploaded_qr_file.read()
            raw_text, scanned_id, msg = decode_qr_image(qr_bytes)
            if scanned_id:
                st.session_state["target_id"] = scanned_id
                st.success(f"Detected QR Reference: `{scanned_id}`")
                st.rerun()
            else:
                st.error(f"❌ {msg}")

    with tab_manual:
        manual_input_id = st.text_input("Enter QR Reference ID directly", placeholder="e.g. 550e8400-e29b-41d4-a716-446655440000")
        if st.button("LOAD PACKAGE", use_container_width=True):
            if manual_input_id.strip():
                extracted = extract_unique_id_from_url(manual_input_id.strip())
                if extracted:
                    st.session_state["target_id"] = extracted
                    st.rerun()
                else:
                    st.error("Invalid QR Reference ID format.")

    st.info("👈 Please scan a QR code, upload an image, or enter a QR reference ID above to begin.")
    st.stop()

# =========================================================
# LOAD RECORD & ACCESSIBILITY CHECK
# =========================================================
qr_record = get_qr_code_by_id(target_id)

if not qr_record:
    st.error(f"❌ No encrypted package found for QR Reference ID: `{target_id}`")
    if st.button("🔄 Scan Another QR Code"):
        st.session_state.pop("target_id", None)
        st.query_params.clear()
        st.rerun()
    st.stop()

# Check package accessibility
is_accessible, reason = check_qr_accessibility(qr_record)
if not is_accessible:
    st.error(f"⛔ ACCESS DENIED: {reason}")
    if st.button("🔄 Scan Another QR Code"):
        st.session_state.pop("target_id", None)
        st.query_params.clear()
        st.rerun()
    st.stop()

# Option to scan a different QR code
top_col1, top_col2 = st.columns([3, 1])
with top_col2:
    if st.button("🔄 Scan Different QR", use_container_width=True):
        st.session_state.pop("target_id", None)
        st.session_state.pop(f"decrypted_{target_id}", None)
        st.query_params.clear()
        st.rerun()

# =========================================================
# STAGE 2: PASSWORD AUTHENTICATION SCREEN (If not unlocked)
# =========================================================
if f"decrypted_{target_id}" not in st.session_state:
    st.markdown(f"""
    <div class="locked-box">
        <div class="locked-icon">🔐</div>
        <h2 style="font-family:Orbitron; color:#00f3ff; margin-bottom:0.5rem;">{qr_record['title']}</h2>
        <p style="color:#94a3b8;">{qr_record.get('description') or 'Encrypted Confidential Package'}</p>
        <div style="margin-top:1rem;">
            <span class="cyber-badge cyber-badge-active">STATUS: ACTIVE</span>
            {f'<span class="cyber-badge cyber-badge-one-time">🔥 ONE-TIME VIEW</span>' if qr_record.get('one_time_view') else ''}
        </div>
        <p style="font-size:0.85rem; color:#64748b; margin-top:0.75rem;">Created: {format_datetime(qr_record['created_at'])}</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Password Entry Form
    with st.form("decryption_form"):
        st.markdown("### 🔑 Enter Decryption Password")
        decrypt_password = st.text_input("Password", type="password", placeholder="••••••••", label_visibility="collapsed")
        unlock_button = st.form_submit_button("🔓 UNLOCK & DECRYPT CONTENT", use_container_width=True)

    if unlock_button:
        if not decrypt_password:
            st.error("Please enter the decryption password.")
            st.stop()

        enc_path = qr_record["encrypted_data_path"]
        encrypted_bytes = read_encrypted_payload(enc_path)

        if not encrypted_bytes:
            st.error("❌ Encrypted payload file missing or unreadable from storage.")
            log_access_event(target_id, "failed_attempt")
            st.stop()

        # Attempt Decryption
        success, secret_text, files_dict, err_msg = decrypt_payload_package(
            encrypted_bytes=encrypted_bytes,
            salt_hex=qr_record["salt"],
            password=decrypt_password
        )

        if not success:
            log_access_event(target_id, "failed_attempt")
            st.markdown("""
            <div style="background: rgba(255, 42, 95, 0.2); border: 1px solid #ff2a5f; border-radius: 10px; padding: 1rem; text-align: center; color: #ff2a5f; font-family: Orbitron; font-weight: bold; margin-top: 1rem;">
                ❌ INCORRECT PASSWORD - ACCESS DENIED
            </div>
            """, unsafe_allow_html=True)
            st.stop()

        # Successful Decryption -> Store in Session State & Rerun
        log_access_event(target_id, "view")
        increment_view_count(target_id)
        st.session_state[f"decrypted_{target_id}"] = {
            "text": secret_text,
            "files": files_dict,
            "unlocked_at": datetime.now().isoformat()
        }

        # One-Time View Burn Logic
        if qr_record.get("one_time_view"):
            update_qr_status(target_id, "burned")
            delete_qr_package(target_id, qr_record["encrypted_data_path"], qr_record["qr_code_path"])
            log_access_event(target_id, "burned")
            st.session_state[f"burned_{target_id}"] = True

        st.rerun()

# =========================================================
# STAGE 3: DECRYPTED SECRET MESSAGE SCREEN (After password)
# =========================================================
if f"decrypted_{target_id}" in st.session_state:
    payload = st.session_state[f"decrypted_{target_id}"]

    if st.session_state.get(f"burned_{target_id}"):
        st.warning("🔥 ONE-TIME VIEW TRIGGERED: This package has been permanently destroyed from server storage.")

    st.markdown("""
    <div class="decrypted-box">
        <h2 style="color:#00ff66; font-family:Orbitron; margin-bottom:0.25rem;">🔓 DECRYPTED SECRET VAULT</h2>
        <p style="color:#94a3b8; font-size:0.85rem;">Authenticated & Decrypted via AES-256 Fernet Engine</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # 1. Secret Message Text Area
    if payload["text"]:
        st.markdown("### 💬 Secret Text Message")
        st.code(payload["text"], language="markdown")
        st.download_button(
            label="📥 Download Secret Text (.txt)",
            data=payload["text"].encode('utf-8'),
            file_name=f"Secret_Message_{target_id[:8]}.txt",
            mime="text/plain",
            key=f"dl_txt_msg_{target_id}"
        )

    # 2. Attached Files Display
    files_dict = payload["files"]
    if files_dict:
        st.markdown(f"### 📂 Attached Files ({len(files_dict)})")

        for filename, file_bytes in files_dict.items():
            cat = get_file_category(filename)
            size_str = format_bytes(len(file_bytes))

            with st.expander(f"📄 {filename} ({size_str})", expanded=True):
                # Render Inline Media Previews & Downloads
                if cat == 'image':
                    st.image(file_bytes, caption=filename, use_container_width=True)
                    st.download_button(
                        label=f"📥 Download Image ({filename})",
                        data=file_bytes,
                        file_name=filename,
                        mime="image/png" if filename.lower().endswith(".png") else "image/jpeg",
                        key=f"dl_img_{filename}_{target_id}"
                    )
                elif cat == 'video':
                    st.video(file_bytes)
                    st.download_button(
                        label=f"📥 Download Video ({filename})",
                        data=file_bytes,
                        file_name=filename,
                        key=f"dl_vid_{filename}_{target_id}"
                    )
                elif cat == 'audio':
                    st.audio(file_bytes)
                    st.download_button(
                        label=f"📥 Download Audio ({filename})",
                        data=file_bytes,
                        file_name=filename,
                        key=f"dl_aud_{filename}_{target_id}"
                    )
                elif cat == 'text':
                    try:
                        st.text(file_bytes.decode('utf-8'))
                    except Exception:
                        pass
                    st.download_button(
                        label=f"📥 Download File ({filename})",
                        data=file_bytes,
                        file_name=filename,
                        mime="text/plain",
                        key=f"dl_txt_file_{filename}_{target_id}"
                    )
                else:
                    st.download_button(
                        label=f"📥 Download File ({filename})",
                        data=file_bytes,
                        file_name=filename,
                        key=f"dl_gen_file_{filename}_{target_id}"
                    )
