"""
⚡ Encrypted QR Messenger - Main Entry Point & Landing Page
Production-ready secure messaging and file sharing web platform.
"""

import streamlit as st
import os
from core.storage import ensure_directories_exist
from core.database import init_db
from core.utils import load_css

# Streamlit Page Setup
st.set_page_config(
    page_title="⚡ Encrypted QR Messenger",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize application directories & database
ensure_directories_exist()
init_db()

# Load Cyberpunk styling
load_css()

# Sidebar Brand Header
with st.sidebar:
    st.markdown("### ⚡ QR Messenger")
    st.caption("🔒 Cyber Security Encryption Vault")
    st.markdown("---")
    st.markdown("#### 🚀 Quick Actions")
    st.page_link("pages/1_🔐_Generate_QR.py", label="Encrypt & Generate QR", icon="🔐")
    st.page_link("pages/2_📷_Scan_QR.py", label="Scan & Decrypt QR", icon="📷")
    st.page_link("pages/3_📊_Dashboard.py", label="Analytics Dashboard", icon="📊")
    st.page_link("pages/4_📜_History.py", label="Message History", icon="📜")
    st.page_link("pages/5_⚙_Settings.py", label="Vault Settings", icon="⚙")
    st.markdown("---")
    st.info("🛡️ Zero-Knowledge AES-256 Storage Engine")

# Check if direct ID query parameter exists
query_params = st.query_params
direct_id = query_params.get("id")

if direct_id:
    st.session_state["target_id"] = direct_id
    st.switch_page("pages/2_📷_Scan_QR.py")

# Hero Header Banner
st.markdown("""
<div class="cyber-hero-container">
    <div class="cyber-title">⚡ ENCRYPTED QR MESSENGER</div>
    <div class="cyber-tagline">Securely Encrypt, Share, and Protect Your Confidential Information</div>
</div>
""", unsafe_allow_html=True)

# Direct ID Lookup Box
st.markdown("### 🔍 Direct Package Lookup")
lookup_col1, lookup_col2 = st.columns([3, 1])

with lookup_col1:
    search_id = st.text_input(
        "Enter Unique QR Reference ID",
        placeholder="e.g. 550e8400-e29b-41d4-a716-446655440000",
        label_visibility="collapsed"
    )

with lookup_col2:
    if st.button("🔓 UNLOCK NOW", use_container_width=True):
        if search_id.strip():
            st.switch_page("pages/2_📷_Scan_QR.py")
        else:
            st.error("Please enter a valid QR reference ID.")

st.markdown("<br>", unsafe_allow_html=True)

# Feature Highlights Cards
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("""
    <div class="cyber-card">
        <h3 style="color:#00f3ff; font-family:Orbitron;">🔐 AES-256 Encryption</h3>
        <p style="color:#94a3b8; font-size:0.9rem;">
            All text and attachments are encrypted with PBKDF2-HMAC-SHA256 (100k iterations) & AES-256 Fernet ciphers.
        </p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="cyber-card cyber-card-purple">
        <h3 style="color:#9d4edd; font-family:Orbitron;">📂 Multi-File Vault</h3>
        <p style="color:#94a3b8; font-size:0.9rem;">
            Attach Images, PDFs, Word docs, Excel sheets, ZIP archives, Video, and Audio files in a single encrypted bundle.
        </p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="cyber-card">
        <h3 style="color:#00f3ff; font-family:Orbitron;">🔥 One-Time Access</h3>
        <p style="color:#94a3b8; font-size:0.9rem;">
            Set auto-burn policies on decryption, expiration timestamps, or maximum view & download thresholds.
        </p>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div class="cyber-card cyber-card-purple">
        <h3 style="color:#9d4edd; font-family:Orbitron;">🎨 Styled QR Engine</h3>
        <p style="color:#94a3b8; font-size:0.9rem;">
            Generate high-res custom QR codes with custom hex colors, embedded logo badges, PNG, SVG, and PDF exports.
        </p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Supported File Types Grid
st.markdown("### 📦 Supported File Formats")
f_col1, f_col2, f_col3 = st.columns(3)

with f_col1:
    st.markdown("""
    - **Documents**: `TXT`, `PDF`, `DOCX`, `XLSX`, `PPTX`
    - **Archives**: `ZIP`, `RAR`
    """)

with f_col2:
    st.markdown("""
    - **Images**: `PNG`, `JPG`, `JPEG`, `WEBP`, `GIF`
    - **Audio**: `MP3`, `WAV`
    """)

with f_col3:
    st.markdown("""
    - **Videos**: `MP4`, `AVI`, `MOV`
    - **Multi-File**: Combine multiple formats into 1 QR
    """)

# Footer
st.markdown("""
<div class="cyber-footer">
    ⚡ Encrypted QR Messenger &bull; Production-Ready Cybersecurity Solution &bull; MIT License
</div>
""", unsafe_allow_html=True)
