"""
Encrypted QR Code Generator Page
Allows users to encrypt confidential text and files into a custom-styled QR code.
"""

import uuid
import datetime
import streamlit as st

from core.storage import ensure_directories_exist, save_encrypted_payload
from core.database import insert_qr_code, init_db
from core.encryption import encrypt_payload_package
from core.qr_generator import save_qr_code, export_qr_to_svg, export_qr_to_pdf
from core.validators import validate_password_strength, validate_file_list
from core.utils import load_css, build_qr_url, format_bytes, get_local_network_ip

# Page configuration
st.set_page_config(
    page_title="Generate QR - Encrypted QR Messenger",
    page_icon="🔐",
    layout="wide"
)

ensure_directories_exist()
init_db()
load_css()

st.markdown("""
<div class="cyber-hero-container">
    <div class="cyber-title">🔐 GENERATE ENCRYPTED QR</div>
    <div class="cyber-tagline">Encrypt secret text and multi-format files into a secure, zero-knowledge QR code</div>
</div>
""", unsafe_allow_html=True)

# Main form container
with st.form("qr_generation_form", clear_on_submit=False):
    st.markdown("### 📝 1. Secret Content")
    col_t1, col_t2 = st.columns([2, 1])
    
    with col_t1:
        title = st.text_input("Secret Title *", placeholder="e.g. Server Credentials / Private Key Backup")
    with col_t2:
        description = st.text_input("Description (Optional)", placeholder="e.g. Confidential Operations Team")

    secret_message = st.text_area(
        "Secret Message / Note",
        placeholder="Type your sensitive text, API keys, credentials, or notes here...",
        height=150
    )

    st.markdown("### 📂 2. File Attachments (Optional)")
    uploaded_files = st.file_uploader(
        "Upload files (Images, PDFs, Word, Excel, ZIP, MP4, MP3...)",
        accept_multiple_files=True,
        help="Allowed: TXT, PNG, JPG, JPEG, WEBP, GIF, PDF, DOCX, XLSX, PPTX, ZIP, RAR, MP4, AVI, MOV, MP3, WAV (Max 50MB aggregate)"
    )

    if uploaded_files:
        is_files_valid, file_err, total_mb = validate_file_list(uploaded_files)
        if not is_files_valid:
            st.error(f"❌ {file_err}")
        else:
            st.success(f"Attached {len(uploaded_files)} file(s) total ({total_mb:.2f} MB).")

    st.markdown("---")
    st.markdown("### 🔑 3. Encryption & Access Control")
    col_p1, col_p2 = st.columns(2)
    
    with col_p1:
        password = st.text_input("Encryption Password *", type="password", help="Minimum 6 characters")
    with col_p2:
        confirm_password = st.text_input("Confirm Password *", type="password")

    st.markdown("#### ⏳ Expiration & Burn Options")
    col_e1, col_e2, col_e3, col_e4 = st.columns(4)

    with col_e1:
        use_expiration = st.checkbox("Set Expiration Date")
        expiration_date = st.date_input("Expiration Date", min_value=datetime.date.today(), disabled=not use_expiration)

    with col_e2:
        expiration_time = st.time_input("Expiration Time", datetime.time(23, 59), disabled=not use_expiration)

    with col_e3:
        one_time_view = st.checkbox("🔥 One-Time View (Auto-Burn)", help="Permanently destroys encrypted package after the first decryption")

    with col_e4:
        max_views = st.number_input("Max View Limit", min_value=0, value=0, help="0 = Unlimited")

    st.markdown("---")
    st.markdown("### 🎨 4. Custom QR Styling & Network Host")
    col_c1, col_c2, col_c3 = st.columns(3)

    with col_c1:
        qr_fill_color = st.color_picker("QR Foreground Color", "#00f3ff")
    with col_c2:
        qr_back_color = st.color_picker("QR Background Color", "#080911")
    with col_c3:
        logo_upload = st.file_uploader("Center Logo Image (Optional)", type=["png", "jpg", "jpeg"])

    default_ip_url = f"http://{get_local_network_ip()}:8501"
    custom_base_url = st.text_input(
        "📱 QR Redirect Host URL (For Phone Scanning)",
        value=default_ip_url,
        help="Use your local network IP (e.g. http://192.168.0.130:8501) so smartphones on your Wi-Fi can open the scanned QR link!"
    )

    submit_button = st.form_submit_button("⚡ GENERATE ENCRYPTED QR CODE", use_container_width=True)

# Form Submission Workflow
if submit_button:
    # 1. Validation
    if not title.strip():
        st.error("Please enter a Secret Title.")
        st.stop()

    if not secret_message.strip() and not uploaded_files:
        st.error("Please provide either a secret text message or at least one uploaded file.")
        st.stop()

    is_pass_valid, pass_err = validate_password_strength(password, confirm_password)
    if not is_pass_valid:
        st.error(f"❌ {pass_err}")
        st.stop()

    if uploaded_files:
        is_files_valid, file_err, _ = validate_file_list(uploaded_files)
        if not is_files_valid:
            st.error(f"❌ {file_err}")
            st.stop()

    with st.spinner("🔒 Encrypting payload with AES-256 and generating QR Code..."):
        # 2. Process Files
        file_tuples = []
        file_types = []
        total_bytes = 0

        if uploaded_files:
            for f in uploaded_files:
                content = f.read()
                file_tuples.append((f.name, content))
                ext = f.name.split('.')[-1].lower()
                if ext not in file_types:
                    file_types.append(ext)
                total_bytes += len(content)

        # 3. Perform Encryption
        encrypted_bytes, salt_hex, auth_hash = encrypt_payload_package(
            secret_text=secret_message,
            files=file_tuples,
            password=password
        )

        # 4. Generate Unique ID & Storage
        unique_id = str(uuid.uuid4())
        enc_file_path = save_encrypted_payload(unique_id, encrypted_bytes)

        # 5. Expiration Date calculation
        expires_at_iso = None
        if use_expiration:
            dt_combined = datetime.datetime.combine(expiration_date, expiration_time)
            expires_at_iso = dt_combined.isoformat()

        # 6. Generate QR Code
        qr_url = build_qr_url(unique_id, base_url=custom_base_url)
        logo_bytes = logo_upload.read() if logo_upload else None

        png_qr_path = save_qr_code(
            unique_id=unique_id,
            data_url=qr_url,
            fill_color=qr_fill_color,
            back_color=qr_back_color,
            logo_bytes=logo_bytes
        )

        # 7. Record in Database
        qr_record = {
            "unique_id": unique_id,
            "title": title,
            "description": description,
            "created_at": datetime.datetime.now().isoformat(),
            "expires_at": expires_at_iso,
            "max_views": max_views if max_views > 0 else None,
            "max_downloads": None,
            "one_time_view": one_time_view,
            "salt": salt_hex,
            "auth_hash": auth_hash,
            "encrypted_data_path": enc_file_path,
            "qr_code_path": png_qr_path,
            "status": "active",
            "qr_color": qr_fill_color,
            "file_types": file_types,
            "file_size_bytes": total_bytes + len(secret_message.encode('utf-8'))
        }

        insert_qr_code(qr_record)

        st.success("🎉 ENCRYPTED QR CODE GENERATED SUCCESSFULLY!")
        st.session_state["latest_qr"] = {
            "unique_id": unique_id,
            "title": title,
            "url": qr_url,
            "png_path": png_qr_path,
            "fill_color": qr_fill_color,
            "back_color": qr_back_color,
            "logo_bytes": logo_bytes
        }

# Render Generated QR Results
if "latest_qr" in st.session_state:
    l_qr = st.session_state["latest_qr"]
    st.markdown("---")
    st.markdown("## 📱 Generated Encrypted QR Code")

    qr_col1, qr_col2 = st.columns([1, 2])

    with qr_col1:
        st.image(l_qr["png_path"], caption=f"QR ID: {l_qr['unique_id']}", use_container_width=True)

    with qr_col2:
        st.markdown(f"### Title: `{l_qr['title']}`")
        st.markdown(f"**Reference Unique ID:** `{l_qr['unique_id']}`")
        st.markdown(f"**Decryption Link:**")
        st.code(l_qr["url"], language="text")

        st.markdown("#### 📥 Download Formats")
        d_col1, d_col2, d_col3 = st.columns(3)

        # PNG Download
        with open(l_qr["png_path"], "rb") as f:
            png_bytes = f.read()

        d_col1.download_button(
            label="Download PNG",
            data=png_bytes,
            file_name=f"QR_{l_qr['unique_id'][:8]}.png",
            mime="image/png",
            use_container_width=True
        )

        # SVG Export
        svg_str = export_qr_to_svg(
            data_url=l_qr["url"],
            fill_color=l_qr["fill_color"],
            back_color=l_qr["back_color"]
        )
        d_col2.download_button(
            label="Download SVG",
            data=svg_str.encode('utf-8'),
            file_name=f"QR_{l_qr['unique_id'][:8]}.svg",
            mime="image/svg+xml",
            use_container_width=True
        )

        # PDF Export
        pdf_bytes = export_qr_to_pdf(
            title=l_qr["title"],
            unique_id=l_qr["unique_id"],
            data_url=l_qr["url"],
            fill_color=l_qr["fill_color"],
            back_color=l_qr["back_color"],
            logo_bytes=l_qr["logo_bytes"]
        )
        d_col3.download_button(
            label="Download PDF",
            data=pdf_bytes,
            file_name=f"QR_{l_qr['unique_id'][:8]}.pdf",
            mime="application/pdf",
            use_container_width=True
        )
