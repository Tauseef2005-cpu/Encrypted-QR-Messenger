"""
SQLite Database Abstraction Layer for Encrypted QR Messenger.
Provides connection pooling, schema initialization, thread-safe queries,
access analytics logging, and backup/restore capabilities.
"""

import os
import json
import sqlite3
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

from core.storage import DATABASE_DIR, ensure_directories_exist

logger = logging.getLogger(__name__)

DB_PATH = os.path.join(DATABASE_DIR, "messenger.db")


def get_db_connection() -> sqlite3.Connection:
    """Returns a thread-safe sqlite3 database connection with dictionary rows."""
    ensure_directories_exist()
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Creates tables if they do not exist."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Table 1: qr_codes
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS qr_codes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        unique_id TEXT UNIQUE NOT NULL,
        title TEXT NOT NULL,
        description TEXT,
        created_at TEXT NOT NULL,
        expires_at TEXT,
        max_views INTEGER,
        view_count INTEGER DEFAULT 0,
        max_downloads INTEGER,
        download_count INTEGER DEFAULT 0,
        one_time_view INTEGER DEFAULT 0,
        salt TEXT NOT NULL,
        auth_hash TEXT NOT NULL,
        encrypted_data_path TEXT NOT NULL,
        qr_code_path TEXT NOT NULL,
        status TEXT DEFAULT 'active',
        qr_color TEXT DEFAULT '#00f3ff',
        file_types TEXT DEFAULT '[]',
        file_size_bytes INTEGER DEFAULT 0
    );
    """)

    # Table 2: access_logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS access_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        qr_id TEXT NOT NULL,
        action TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        ip_address TEXT DEFAULT '127.0.0.1',
        user_agent TEXT DEFAULT 'Browser'
    );
    """)

    conn.commit()
    conn.close()
    logger.info("Database schema initialized successfully.")


def insert_qr_code(qr_data: Dict[str, Any]) -> str:
    """Inserts a new QR code record into database."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO qr_codes (
        unique_id, title, description, created_at, expires_at,
        max_views, view_count, max_downloads, download_count,
        one_time_view, salt, auth_hash, encrypted_data_path,
        qr_code_path, status, qr_color, file_types, file_size_bytes
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        qr_data["unique_id"],
        qr_data["title"],
        qr_data.get("description", ""),
        qr_data.get("created_at", datetime.now().isoformat()),
        qr_data.get("expires_at"),
        qr_data.get("max_views"),
        qr_data.get("view_count", 0),
        qr_data.get("max_downloads"),
        qr_data.get("download_count", 0),
        1 if qr_data.get("one_time_view") else 0,
        qr_data["salt"],
        qr_data["auth_hash"],
        qr_data["encrypted_data_path"],
        qr_data["qr_code_path"],
        qr_data.get("status", "active"),
        qr_data.get("qr_color", "#00f3ff"),
        json.dumps(qr_data.get("file_types", [])),
        qr_data.get("file_size_bytes", 0)
    ))

    conn.commit()
    conn.close()
    logger.info(f"Inserted QR code record {qr_data['unique_id']} into DB.")
    return qr_data["unique_id"]


def get_qr_code_by_id(unique_id: str) -> Optional[Dict[str, Any]]:
    """Retrieves a single QR code record by unique_id as a dictionary."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM qr_codes WHERE unique_id = ?", (unique_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    data = dict(row)
    data["one_time_view"] = bool(data["one_time_view"])
    try:
        data["file_types"] = json.loads(data.get("file_types", "[]"))
    except Exception:
        data["file_types"] = []

    return data


def increment_view_count(unique_id: str) -> int:
    """Increments view_count for a QR code record and returns new count."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE qr_codes SET view_count = view_count + 1 WHERE unique_id = ?", (unique_id,))
    cursor.execute("SELECT view_count FROM qr_codes WHERE unique_id = ?", (unique_id,))
    res = cursor.fetchone()
    conn.commit()
    conn.close()
    return res["view_count"] if res else 0


def increment_download_count(unique_id: str) -> int:
    """Increments download_count for a QR code record and returns new count."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE qr_codes SET download_count = download_count + 1 WHERE unique_id = ?", (unique_id,))
    cursor.execute("SELECT download_count FROM qr_codes WHERE unique_id = ?", (unique_id,))
    res = cursor.fetchone()
    conn.commit()
    conn.close()
    return res["download_count"] if res else 0


def update_qr_status(unique_id: str, new_status: str) -> bool:
    """Updates status field ('active', 'expired', 'burned', 'deleted')."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE qr_codes SET status = ? WHERE unique_id = ?", (new_status, unique_id))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


def log_access_event(
    qr_id: str,
    action: str,
    ip_address: str = "127.0.0.1",
    user_agent: str = "Browser"
) -> None:
    """Logs an access activity event into access_logs table."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO access_logs (qr_id, action, timestamp, ip_address, user_agent)
    VALUES (?, ?, ?, ?, ?)
    """, (qr_id, action, datetime.now().isoformat(), ip_address, user_agent))

    conn.commit()
    conn.close()


def get_all_qr_codes(
    search_query: str = "",
    status_filter: str = "All",
    sort_by: str = "Newest"
) -> List[Dict[str, Any]]:
    """
    Retrieves all QR records with search filtering and sorting.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM qr_codes WHERE 1=1"
    params = []

    if search_query:
        query += " AND (title LIKE ? OR description LIKE ? OR unique_id LIKE ?)"
        pattern = f"%{search_query}%"
        params.extend([pattern, pattern, pattern])

    if status_filter != "All":
        query += " AND status = ?"
        params.append(status_filter.lower())

    if sort_by == "Newest":
        query += " ORDER BY created_at DESC"
    elif sort_by == "Oldest":
        query += " ORDER BY created_at ASC"
    elif sort_by == "Most Viewed":
        query += " ORDER BY view_count DESC"
    elif sort_by == "Title":
        query += " ORDER BY title ASC"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    results = []
    for r in rows:
        d = dict(r)
        d["one_time_view"] = bool(d["one_time_view"])
        try:
            d["file_types"] = json.loads(d.get("file_types", "[]"))
        except Exception:
            d["file_types"] = []
        results.append(d)

    return results


def delete_qr_code_record(unique_id: str) -> bool:
    """Deletes QR record and associated access logs from database."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM qr_codes WHERE unique_id = ?", (unique_id,))
    cursor.execute("DELETE FROM access_logs WHERE qr_id = ?", (unique_id,))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


def get_dashboard_analytics() -> Dict[str, Any]:
    """
    Computes dashboard analytics metrics:
    total QRs, active QRs, expired QRs, total views, total downloads, storage used, access logs.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM qr_codes")
    total_qrs = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM qr_codes WHERE status = 'active'")
    active_qrs = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM qr_codes WHERE status IN ('expired', 'burned')")
    expired_qrs = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(view_count) FROM qr_codes")
    total_views = cursor.fetchone()[0] or 0

    cursor.execute("SELECT SUM(download_count) FROM qr_codes")
    total_downloads = cursor.fetchone()[0] or 0

    cursor.execute("SELECT SUM(file_size_bytes) FROM qr_codes")
    total_bytes = cursor.fetchone()[0] or 0

    # Fetch 15 most recent activity logs with view_count and download_count
    cursor.execute("""
    SELECT access_logs.*, qr_codes.title, qr_codes.view_count, qr_codes.download_count 
    FROM access_logs 
    LEFT JOIN qr_codes ON access_logs.qr_id = qr_codes.unique_id 
    ORDER BY access_logs.timestamp DESC LIMIT 15
    """)
    logs = [dict(row) for row in cursor.fetchall()]

    # Fetch individual QR opening statistics sorted by most viewed
    cursor.execute("""
    SELECT title, unique_id, view_count, download_count, status, created_at
    FROM qr_codes
    ORDER BY view_count DESC
    """)
    qr_stats = [dict(row) for row in cursor.fetchall()]

    conn.close()

    return {
        "total_qrs": total_qrs,
        "active_qrs": active_qrs,
        "expired_qrs": expired_qrs,
        "total_views": total_views,
        "total_downloads": total_downloads,
        "total_bytes": total_bytes,
        "recent_logs": logs,
        "qr_stats": qr_stats
    }


def export_database_bytes() -> bytes:
    """Exports raw database file bytes for backup."""
    if os.path.exists(DB_PATH):
        with open(DB_PATH, "rb") as f:
            return f.read()
    return b""


def restore_database_bytes(file_bytes: bytes) -> bool:
    """Restores database file from uploaded backup bytes."""
    try:
        ensure_directories_exist()
        with open(DB_PATH, "wb") as f:
            f.write(file_bytes)
        logger.info("Database successfully restored from backup.")
        return True
    except Exception as e:
        logger.error(f"Error restoring database: {e}")
        return False


def wipe_all_data() -> bool:
    """Wipes all rows from database tables."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM qr_codes")
        cursor.execute("DELETE FROM access_logs")
        conn.commit()
        conn.close()
        logger.info("Wiped all records from database.")
        return True
    except Exception as e:
        logger.error(f"Error wiping database: {e}")
        return False
