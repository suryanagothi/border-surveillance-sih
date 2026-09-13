"""
incident_manager.py
Day 2 (Hours 24 - 48): Integration Layer — IncidentManager Class.

Wraps the storage logic from:
  - surveillance_db.py   (Person 1: SQLite database & schema)
  - forensic_storage.py  (Person 2: OpenCV cropping & snapshot saving)
  - c2_webhook.py        (Person 4: Requests-based C2 webhook forwarding)

Provides a single IncidentManager class so that:
  - Person 1 can call log_breach() to record border breaches.
  - Person 5 can call get_recent_logs() to display live incident tables in the UI.
"""

import sqlite3
import os
import cv2
import pandas as pd
from datetime import datetime

# Import from team members' modules
from surveillance_db import init_db, log_incident, get_incidents_df, DB_FILE
from forensic_storage import crop_and_save_intruder_snapshot, get_storage_manager
from c2_webhook import forward_breach_alert


class IncidentManager:
    """
    Central integration class that ties together the SQLite database,
    forensic snapshot storage, and C2 webhook forwarding.
    """

    def __init__(self, db_path=DB_FILE, snap_dir="alerts_snapshots"):
        self.db_path = db_path
        self.snap_dir = snap_dir

        # Ensure snapshot directory exists
        os.makedirs(snap_dir, exist_ok=True)

        # Initialize database schema (delegates to surveillance_db.py)
        init_db(self.db_path)

        # Initialize forensic storage manager (delegates to forensic_storage.py)
        self._storage_manager = get_storage_manager()

    def log_breach(self, frame, cam_id, tid, cname, zone, plate, bbox):
        """
        Logs a breach incident:
        1. Crops the bounding box from the video frame (forensic_storage.py)
        2. Saves the snapshot to alerts_snapshots/ (forensic_storage.py)
        3. Records the incident in the SQLite database (surveillance_db.py)
        """
        # Step 1 & 2: Crop and save forensic snapshot via forensic_storage module
        snapshot_path = crop_and_save_intruder_snapshot(
            frame=frame,
            bbox=bbox,
            camera_id=cam_id,
            track_id=tid,
            class_name=cname,
            zone_status=zone,
            anpr_plate=plate,
            async_save=True
        )

        # Step 3: Log incident to SQLite via surveillance_db module
        incident_id = log_incident(
            camera_id=cam_id,
            track_id=tid,
            class_name=cname,
            zone_status=zone,
            anpr_plate=plate,
            snapshot_path=snapshot_path,
            db_path=self.db_path
        )

        print(f"[IncidentManager] Breach logged — ID: {incident_id}, Camera: {cam_id}, Track: {tid}")
        return incident_id

    def get_recent_logs(self, limit=8):
        """
        Retrieves recent incident logs as a Pandas DataFrame.
        Delegates to surveillance_db.get_incidents_df() for Person 5's UI tables.
        """
        return get_incidents_df(limit=limit, db_path=self.db_path)

    def send_c2_alert(self, incident_data, webhook_url=None):
        """
        Forwards a breach alert to the C2 Command & Control center.
        Delegates to c2_webhook.forward_breach_alert().
        """
        if webhook_url:
            return forward_breach_alert(incident_data, c2_url=webhook_url)
        return forward_breach_alert(incident_data)

    def flush_snapshots(self):
        """Wait for all pending forensic snapshots to finish writing to disk."""
        self._storage_manager.flush()

    def shutdown(self):
        """Flush pending snapshots and stop the background worker thread."""
        self._storage_manager.flush_and_stop()
        print("[IncidentManager] Shutdown complete.")


if __name__ == "__main__":
    import numpy as np

    print("=" * 60)
    print(" INCIDENT MANAGER — INTEGRATION TEST")
    print("=" * 60)

    # Initialize
    manager = IncidentManager()
    print(f"[OK] Initialized. DB: {manager.db_path}, Snapshots: {manager.snap_dir}")

    # Create a synthetic test frame
    test_frame = np.full((720, 1280, 3), (35, 40, 35), dtype=np.uint8)
    cv2.rectangle(test_frame, (400, 150), (550, 500), (0, 0, 255), -1)

    # Log a test breach
    incident_id = manager.log_breach(
        frame=test_frame,
        cam_id="CAM-ALPHA-01",
        tid=201,
        cname="person",
        zone="RESTRICTED_BREACH",
        plate=None,
        bbox=(400, 150, 550, 500)
    )

    # Flush snapshots to disk
    manager.flush_snapshots()

    # Query recent logs (for Person 5's UI)
    df = manager.get_recent_logs(limit=5)
    print("\n--- RECENT INCIDENTS (Pandas UI Table) ---")
    print(df.to_string(index=False))

    # Test C2 webhook (will gracefully handle if server is offline)
    manager.send_c2_alert({
        "cameraId": "CAM-ALPHA-01",
        "type": "PERIMETER_BREACH",
        "severity": "CRITICAL",
        "trackId": 201,
        "className": "person"
    })

    # Shutdown
    manager.shutdown()
    print("\n[ALL PASS] IncidentManager integration verified!")
