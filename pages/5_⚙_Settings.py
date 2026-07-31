"""
Vault Settings Page for Encrypted QR Messenger.
Database backup & restore, storage maintenance, theme customization, and master data wipe.
"""

import os
import streamlit as st
from datetime import datetime

from core.storage import ensure_directories_exist, cleanup_temp_dir, get_storage_stats, ENCRYPTED_DIR
from core.database import (
    export_database_bytes, restore_database_bytes, wipe_all_data, get_all_qr_codes,
    delete_qr_code_record, init_db
)
from core.validators import is_qr_expired
from core.utils import load_css, format_bytes

# Page configuration
st.set_page_config(
    page_title="Vault Settings - Encrypted QR Messenger",
    page_icon="⚙",
    layout="wide"
)

ensure_directories_exist()
init_db()
load_css()

st.markdown("""
<div class="cyber-hero-container">
    <div class="cyber-title">⚙ VAULT SETTINGS & MAINTENANCE</div>
    <div class="cyber-tagline">Manage security backups, database restoration, storage quotas, and system maintenance</div>
</div>
""", unsafe_allow_html=True)

# Section 1: Backup & Restore
st.markdown("### 💾 Database Backup & Restoration")
b_col1, b_col2 = st.columns(2)

with b_col1:
    st.markdown("""
    <div class="cyber-card">
        <h4 style="color:#00f3ff; font-family:Orbitron;">📥 Backup Database</h4>
        <p style="color:#94a3b8; font-size:0.85rem;">
            Export complete SQLite database backup containing message metadata and access logs.
        </p>
    </div>
    """, unsafe_allow_html=True)

    db_bytes = export_database_bytes()
    if db_bytes:
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        st.download_button(
            label="💾 EXPORT DATABASE BACKUP (.DB)",
            data=db_bytes,
            file_name=f"messenger_backup_{timestamp_str}.db",
            mime="application/x-sqlite3",
            use_container_width=True
        )
    else:
        st.error("No database file available to export.")

with b_col2:
    st.markdown("""
    <div class="cyber-card cyber-card-purple">
        <h4 style="color:#9d4edd; font-family:Orbitron;">📤 Restore Database</h4>
        <p style="color:#94a3b8; font-size:0.85rem;">
            Restore system state from a previously exported database backup file.
        </p>
    </div>
    """, unsafe_allow_html=True)

    backup_file = st.file_uploader("Upload Backup File (.db)", type=["db", "sqlite3"])
    if backup_file:
        if st.button("🔄 RESTORE DATABASE FROM BACKUP", use_container_width=True):
            success = restore_database_bytes(backup_file.read())
            if success:
                st.success("🎉 Database successfully restored from backup!")
                st.rerun()
            else:
                st.error("❌ Failed to restore database backup.")

st.markdown("---")

# Section 2: Storage Maintenance
st.markdown("### 🧹 Storage Maintenance & Purge")
s_col1, s_col2 = st.columns(2)

with s_col1:
    st.markdown("#### Temporary Cache Cleanup")
    st.caption("Clears temporary decrypted file buffers.")
    if st.button("🧹 CLEAN TEMP DIRECTORY", use_container_width=True):
        cleanup_temp_dir()
        st.success("Cleaned temporary cache files.")

with s_col2:
    st.markdown("#### Auto-Purge Expired Packages")
    st.caption("Permanently deletes encrypted payloads whose expiration date has passed.")
    if st.button("🔥 PURGE ALL EXPIRED PACKAGES", use_container_width=True):
        all_recs = get_all_qr_codes()
        purged_count = 0
        for rec in all_recs:
            if is_qr_expired(rec.get("expires_at")):
                delete_qr_code_record(rec["unique_id"])
                purged_count += 1
        st.success(f"Purged {purged_count} expired package(s).")

st.markdown("---")

# Section 3: Danger Zone / Wipe All Data
st.markdown("### ⚠️ Danger Zone")
st.warning("The actions in this section are irreversible. Proceed with extreme caution.")

with st.expander("🚨 WIPE ALL SYSTEM DATA (FACTORY RESET)"):
    st.markdown("This action will permanently delete all QR records, access logs, and encrypted payload files.")
    confirm_wipe = st.checkbox("I understand that all data will be permanently destroyed.")

    if st.button("🔥 PERMANENTLY WIPE ALL DATA", disabled=not confirm_wipe):
        wipe_all_data()

        # Delete files in encrypted directory
        if os.path.exists(ENCRYPTED_DIR):
            for f in os.listdir(ENCRYPTED_DIR):
                if f.endswith(".enc"):
                    try:
                        os.remove(os.path.join(ENCRYPTED_DIR, f))
                    except Exception:
                        pass

        st.success("🔥 System factory reset complete. All data has been wiped.")
        st.rerun()
