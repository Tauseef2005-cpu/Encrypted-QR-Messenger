"""
General utilities module for Encrypted QR Messenger.
Provides UI CSS injection, file formatting, ZIP packing, and URL generation helpers.
"""

import os
import io
import zipfile
import streamlit as st
from datetime import datetime
from typing import Dict, Any, List, Optional


def load_css(css_file_path: Optional[str] = None) -> None:
    """Injects custom CSS file into Streamlit web application."""
    if css_file_path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        css_file_path = os.path.join(base_dir, "assets", "css", "style.css")

    if os.path.exists(css_file_path):
        with open(css_file_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        st.markdown(f"<style>{css_content}</style>", unsafe_allow_html=True)
    else:
        # Fallback inline CSS if file missing
        st.markdown(
            """
            <style>
            .stApp { background-color: #080911; color: #f0f3fe; }
            </style>
            """,
            unsafe_allow_html=True
        )


def format_bytes(size_bytes: float) -> str:
    """Formats raw byte count into human-readable string (B, KB, MB, GB)."""
    if size_bytes < 0:
        return "0 B"
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    unit_index = 0
    size = float(size_bytes)
    while size >= 1024.0 and unit_index < len(units) - 1:
        size /= 1024.0
        unit_index += 1
    return f"{size:.2f} {units[unit_index]}"


def format_datetime(dt_str: Optional[str], default: str = "N/A") -> str:
    """Formats ISO datetime string into human readable display string."""
    if not dt_str:
        return default
    try:
        dt = datetime.fromisoformat(dt_str)
        return dt.strftime("%b %d, %Y - %I:%M %p")
    except Exception:
        return dt_str


def create_zip_from_files(files_dict: Dict[str, bytes]) -> bytes:
    """
    Creates an in-memory ZIP archive from a dictionary mapping filenames to binary contents.
    Returns ZIP file bytes.
    """
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for filename, content in files_dict.items():
            zip_file.writestr(filename, content)
    zip_buffer.seek(0)
    return zip_buffer.getvalue()


def get_local_network_ip() -> str:
    """Discovers local network IP address (e.g. 192.168.x.x) for mobile device scanning."""
    try:
        import socket
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def build_qr_url(unique_id: str, base_url: Optional[str] = None) -> str:
    """
    Constructs the secure redirection web link to embed inside QR code.
    Replaces localhost/127.0.0.1 with local LAN IP so smartphones can scan and connect.
    """
    local_ip = get_local_network_ip()

    if not base_url:
        # Try retrieving host from Streamlit context headers if available
        try:
            headers = st.context.headers
            host = headers.get("host")
            if host:
                scheme = "https" if "streamlit.app" in host or headers.get("x-forwarded-proto") == "https" else "http"
                base_url = f"{scheme}://{host}"
        except Exception:
            pass

    if not base_url:
        base_url = f"http://{local_ip}:8501"

    # Crucial fix: Replace localhost or 127.0.0.1 with local network IP for mobile phone compatibility
    base_url = base_url.replace("localhost", local_ip).replace("127.0.0.1", local_ip)

    # Strip trailing slash if present
    base_url = base_url.rstrip("/")
    return f"{base_url}/?id={unique_id}"
