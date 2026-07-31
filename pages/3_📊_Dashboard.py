"""
Analytics & Security Dashboard Page for Encrypted QR Messenger.
Displays real-time system metrics, storage usage, activity logs, and access trends.
"""

import pandas as pd
import streamlit as st
from datetime import datetime

from core.storage import ensure_directories_exist, get_storage_stats
from core.database import get_dashboard_analytics, init_db
from core.utils import load_css, format_bytes, format_datetime

# Page configuration
st.set_page_config(
    page_title="Analytics Dashboard - Encrypted QR Messenger",
    page_icon="📊",
    layout="wide"
)

ensure_directories_exist()
init_db()
load_css()

st.markdown("""
<div class="cyber-hero-container">
    <div class="cyber-title">📊 ANALYTICS & SYSTEM DASHBOARD</div>
    <div class="cyber-tagline">Real-time statistics, encrypted storage analytics, and access security logs</div>
</div>
""", unsafe_allow_html=True)

# Fetch analytics metrics
analytics = get_dashboard_analytics()

# Top Metric Cards
m_col1, m_col2, m_col3, m_col4, m_col5 = st.columns(5)

with m_col1:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-label">Total QRs</div>
        <div class="stat-value">{analytics['total_qrs']}</div>
    </div>
    """, unsafe_allow_html=True)

with m_col2:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-label">Active QRs</div>
        <div class="stat-value" style="color:#00ff66;">{analytics['active_qrs']}</div>
    </div>
    """, unsafe_allow_html=True)

with m_col3:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-label">Expired / Burned</div>
        <div class="stat-value" style="color:#ff2a5f;">{analytics['expired_qrs']}</div>
    </div>
    """, unsafe_allow_html=True)

with m_col4:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-label">Total Views</div>
        <div class="stat-value" style="color:#9d4edd;">{analytics['total_views']}</div>
    </div>
    """, unsafe_allow_html=True)

with m_col5:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-label">Total Downloads</div>
        <div class="stat-value" style="color:#3a86ff;">{analytics['total_downloads']}</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Storage & Distribution Breakdown
st.markdown("### 💾 Storage & Activity Overview")
c_col1, c_col2 = st.columns(2)

with c_col1:
    st.markdown("#### Status Breakdown")
    status_df = pd.DataFrame([
        {"Status": "Active", "Count": analytics['active_qrs']},
        {"Status": "Expired / Burned", "Count": analytics['expired_qrs']}
    ])
    st.bar_chart(status_df.set_index("Status"), color="#00f3ff")

with c_col2:
    st.markdown("#### Storage Metrics")
    file_count, disk_mb = get_storage_stats()
    st.metric(label="Stored Encrypted Packages (.enc)", value=f"{file_count} files")
    st.metric(label="Encrypted Storage Footprint", value=f"{disk_mb:.2f} MB")
    st.progress(min(disk_mb / 500.0, 1.0), text=f"Disk Usage ({disk_mb:.1f} MB / 500 MB quota)")

st.markdown("---")

# Recent Security Logs Table
st.markdown("### 🛡️ Recent Security Access Logs")
logs = analytics.get("recent_logs", [])

if not logs:
    st.info("No security access events recorded yet.")
else:
    formatted_logs = []
    for log in logs:
        action_formatted = log["action"].upper()
        if action_formatted == "VIEW":
            action_badge = "🟢 VIEW"
        elif action_formatted == "DOWNLOAD":
            action_badge = "🔵 DOWNLOAD"
        elif action_formatted == "FAILED_ATTEMPT":
            action_badge = "🔴 FAILED ATTEMPT"
        elif action_formatted == "BURNED":
            action_badge = "🔥 BURNED"
        else:
            action_badge = action_formatted

        formatted_logs.append({
            "Timestamp": format_datetime(log["timestamp"]),
            "Action": action_badge,
            "Package Title": log.get("title") or "N/A",
            "Total Opens (Views)": f"👁️ {log.get('view_count', 0)} times",
            "QR ID": log["qr_id"],
            "IP Address": log.get("ip_address", "127.0.0.1")
        })

    logs_df = pd.DataFrame(formatted_logs)
    st.dataframe(logs_df, use_container_width=True, hide_index=True)

st.markdown("---")

# Individual QR Code Opening Statistics Table
st.markdown("### 📈 Individual QR Code Opening Statistics")
qr_stats = analytics.get("qr_stats", [])

if not qr_stats:
    st.info("No QR codes created yet.")
else:
    formatted_stats = []
    for stat in qr_stats:
        status_val = stat.get("status", "active").upper()
        if status_val == "ACTIVE":
            status_badge = "🟢 ACTIVE"
        elif status_val == "BURNED":
            status_badge = "🔥 BURNED"
        else:
            status_badge = "🔴 EXPIRED"

        formatted_stats.append({
            "Package Title": stat["title"],
            "Status": status_badge,
            "Total Opens (Views)": stat.get("view_count", 0),
            "Total Downloads": stat.get("download_count", 0),
            "Created Date": format_datetime(stat.get("created_at")),
            "QR Reference ID": stat["unique_id"]
        })

    stats_df = pd.DataFrame(formatted_stats)
    st.dataframe(stats_df, use_container_width=True, hide_index=True)
