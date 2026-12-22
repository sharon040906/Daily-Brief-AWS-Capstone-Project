import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("gateway.db")

def connect():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS api_keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                key_hash TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                active INTEGER NOT NULL DEFAULT 1
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS request_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                endpoint TEXT NOT NULL,
                status_code INTEGER NOT NULL,
                message TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

def add_api_key(username, key_hash):
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO api_keys (username, key_hash) VALUES (?, ?)",
            (username, key_hash)
        )
        return cur.lastrowid

def get_user_by_hash(key_hash):
    with connect() as conn:
        return conn.execute(
            "SELECT username FROM api_keys WHERE key_hash = ? AND active = 1",
            (key_hash,)
        ).fetchone()

def list_api_keys():
    with connect() as conn:
        return conn.execute(
            "SELECT id, username, created_at, active FROM api_keys ORDER BY id DESC"
        ).fetchall()

def log_request(username, endpoint, status_code, message):
    with connect() as conn:
        conn.execute(
            "INSERT INTO request_logs (username, endpoint, status_code, message) VALUES (?, ?, ?, ?)",
            (username, endpoint, status_code, message)
        )

def count_recent_requests(username, window_start):
    with connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS total FROM request_logs WHERE username = ? AND created_at >= ? AND status_code != 429",
            (username, window_start)
        ).fetchone()
        return row["total"]

def get_logs(limit=100):
    with connect() as conn:
        return conn.execute(
            "SELECT username, endpoint, status_code, message, created_at "
            "FROM request_logs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()

def get_stats():
    with connect() as conn:
        row = conn.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status_code = 200 THEN 1 ELSE 0 END) AS successful,
                SUM(CASE WHEN status_code = 400 THEN 1 ELSE 0 END) AS invalid,
                SUM(CASE WHEN status_code = 401 THEN 1 ELSE 0 END) AS unauthorized,
                SUM(CASE WHEN status_code = 429 THEN 1 ELSE 0 END) AS limited
            FROM request_logs
        """).fetchone()
        users = conn.execute(
            "SELECT COUNT(*) AS total FROM api_keys WHERE active = 1"
        ).fetchone()["total"]
        return {
            "total": row["total"] or 0,
            "successful": row["successful"] or 0,
            "invalid": row["invalid"] or 0,
            "unauthorized": row["unauthorized"] or 0,
            "limited": row["limited"] or 0,
            "users": users
        }
