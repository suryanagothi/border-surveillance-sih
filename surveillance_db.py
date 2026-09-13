"""
surveillance_db.py
Day 1 (Hours 0 - 8): Database Setup & Incident Schema Management.
Uses Python's built-in sqlite3 and pandas for querying data into UI tables.
"""

import sqlite3
from typing import Optional, List, Dict, Any
from datetime import datetime
import pandas as pd


DB_FILE = "surveillance.db"


def init_db(db_path: str = DB_FILE) -> None:
    """
    Initialize SQLite Database surveillance.db and create the incidents table
    with the exact chronological border breach schema.
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS incidents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        camera_id TEXT,
        timestamp TEXT,
        track_id INTEGER,
        class_name TEXT,
        zone_status TEXT,
        anpr_plate TEXT,
        snapshot_path TEXT
    )
    ''')
    
    # Optional performance indices for fast forensic queries
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_incidents_timestamp ON incidents(timestamp)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_incidents_camera ON incidents(camera_id)')
    
    conn.commit()
    conn.close()
    print(f"[DB] Initialized database '{db_path}' with table 'incidents'.")


def log_incident(
    camera_id: str,
    timestamp: Optional[str] = None,
    track_id: Optional[int] = None,
    class_name: str = "intruder",
    zone_status: str = "BREACH_CRITICAL",
    anpr_plate: Optional[str] = None,
    snapshot_path: Optional[str] = None,
    db_path: str = DB_FILE
) -> int:
    """
    Record a chronological border breach incident into SQLite.
    Returns the generated incident ID.
    """
    if timestamp is None:
        timestamp = datetime.now().isoformat()

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute('''
    INSERT INTO incidents (
        camera_id, timestamp, track_id, class_name, zone_status, anpr_plate, snapshot_path
    ) VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        camera_id,
        timestamp,
        track_id,
        class_name,
        zone_status,
        anpr_plate,
        snapshot_path
    ))

    incident_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return incident_id


def get_incidents_df(
    camera_id: Optional[str] = None,
    limit: int = 100,
    db_path: str = DB_FILE
) -> pd.DataFrame:
    """
    Query incidents from SQLite directly into a Pandas DataFrame for UI tables.
    """
    conn = sqlite3.connect(db_path)
    query = "SELECT * FROM incidents"
    params = []

    if camera_id:
        query += " WHERE camera_id = ?"
        params.append(camera_id)

    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df


if __name__ == "__main__":
    init_db()
    test_id = log_incident(
        camera_id="CAM-ALPHA-01",
        track_id=101,
        class_name="person",
        zone_status="RESTRICTED_BREACH",
        anpr_plate=None,
        snapshot_path="alerts_snapshots/sample_intruder.jpg"
    )
    print(f"[DB] Inserted test incident with ID: {test_id}")
    df = get_incidents_df()
    print("\n--- Recent Incidents (Pandas UI Table) ---")
    print(df.to_string(index=False))
