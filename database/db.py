import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "anpr.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    # Vehicles table – registered / allowed vehicles
    cur.execute("""
        CREATE TABLE IF NOT EXISTS vehicles (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            plate_number TEXT    NOT NULL UNIQUE,
            owner_name   TEXT    NOT NULL,
            phone        TEXT,
            vehicle_type TEXT    DEFAULT 'Car',
            notes        TEXT,
            created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Scan logs
    cur.execute("""
        CREATE TABLE IF NOT EXISTS scan_logs (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            plate_number     TEXT,
            image_path       TEXT,
            status           TEXT    DEFAULT 'UNKNOWN',
            confidence       REAL    DEFAULT 0,
            is_valid_format  INTEGER DEFAULT 0,
            scanned_at       DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()
