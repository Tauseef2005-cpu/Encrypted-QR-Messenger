"""
History & Vault Management Page for Encrypted QR Messenger.
Search, filter, view details, redownload QR codes, or delete/burn encrypted packages.
"""

import os
import streamlit as st
from datetime import datetime

from core.storage import ensure_directories_exist, delete_qr_package
from core.database import (
    get_all_qr_codes, delete_qr_code_record, update_qr_status, init_db
)
from core.validators import is_qr_expired
from core.utils import load_css, format_datetime, format_bytes, build_qr_url

# Page configuration
st.set_page_config(
    page_title="Message Vault History - Encrypted QR Messenger",
    page_icon="📜",
    layout="wide"
)

ensure_directories_exist()
init_db()
load_css()

st.markdown("""
<div class="cyber-hero-container">
    <div class="cyber-title">📜 MESSAGE VAULT HISTORY</div>
    <div class="cyber-tagline">Manage, search, filter, export, and destroy your generated QR messenger packages</div>
</div>
""", unsafe_allow_html=True)

# Search & Filter Controls
col_s1, col_s2, col_s3 = st.columns([2, 1, 1])

with col_s1:
    search_query = st.text_input("🔍 Search Vault", placeholder="Search by title, description, or QR ID...")

with col_s2:
    status_filter = st.selectbox("Filter Status", ["All", "Active", "Expired", "Burned"])

with col_s3:
    sort_by = st.selectbox("Sort By", ["Newest", "Oldest", "Most Viewed", "Title"])

# Retrieve list of records
records = get_all_qr_codes(
    search_query=search_query,
    status_filter=status_filter,
    sort_by=sort_by
)

st.markdown(f"**Found {len(records)} record(s)**")
st.markdown("---")

if not records:
    st.info("No encrypted QR packages match your search criteria.")
    st.stop()

for rec in records:
    uid = rec["unique_id"]
    status = rec.get("status", "active")
    
    # Auto-check expiration
    if status == "active" and is_qr_expired(rec.get("expires_at")):
        status = "expired"
        update_qr_status(uid, "expired")

    # Status Badge Styling
    if status == "active":
        badge_html = '<span class="cyber-badge cyber-badge-active">ACTIVE</span>'
    elif status == "burned":
        badge_html = '<span class="cyber-badge cyber-badge-one-time">🔥 BURNED</span>'
    else:
        badge_html = '<span class="cyber-badge cyber-badge-expired">EXPIRED</span>'

    with st.container():
        st.markdown(f"""
        <div class="cyber-card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <h3 style="color:#00f3ff; font-family:Orbitron; margin:0;">{rec['title']}</h3>
                <div>{badge_html}</div>
            </div>
            <p style="color:#94a3b8; font-size:0.9rem; margin-top:0.5rem;">{rec.get('description') or 'No description provided.'}</p>
            <div style="font-size:0.8rem; color:#64748b; margin-top:0.5rem;">
                📅 Created: {format_datetime(rec['created_at'])} &bull; 
                ⌛ Expires: {format_datetime(rec.get('expires_at'), 'Never')} &bull; 
                👁 Views: {rec.get('view_count', 0)} &bull; 
                📥 Downloads: {rec.get('download_count', 0)}
            </div>
        </div>
        """, unsafe_allow_html=True)

        col_act1, col_act2, col_act3, col_act4 = st.columns([1, 1, 1, 1])

        # Action 1: View QR Code
        with col_act1:
            with st.popover("🖼 Preview QR"):
                qr_p = rec.get("qr_code_path")
                if qr_p and os.path.exists(qr_p):
                    st.image(qr_p, caption=f"ID: {uid[:8]}", use_container_width=True)
                else:
                    st.warning("QR Image file missing.")

        # Action 2: Direct Decryption Link
        with col_act2:
            direct_url = build_qr_url(uid)
            with st.popover("🔗 Share Link"):
                st.code(direct_url, language="text")

        # Action 3: Redownload QR PNG
        with col_act3:
            qr_p = rec.get("qr_code_path")
            if qr_p and os.path.exists(qr_p):
                with open(qr_p, "rb") as f:
                    png_data = f.read()
                st.download_button(
                    label="📥 Download QR",
                    data=png_data,
                    file_name=f"QR_{uid[:8]}.png",
                    mime="image/png",
                    key=f"dl_hist_{uid}"
                )
            else:
                st.button("📥 N/A", disabled=True, key=f"dl_dis_{uid}")

        # Action 4: Delete / Burn Package
        with col_act4:
            if st.button("🗑️ Delete / Destroy", key=f"del_{uid}"):
                delete_qr_package(uid, rec.get("encrypted_data_path"), rec.get("qr_code_path"))
                delete_qr_code_record(uid)
                st.success(f"Package `{rec['title']}` deleted.")
                st.rerun()

        st.markdown("<br>", unsafe_allow_html=True)
