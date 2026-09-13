"""
forensic_storage.py
Day 1 (Hours 8 - 24): Forensic Cropping & Evidence Snapshot Storage.
Crops intruder bounding boxes and saves timestamped forensic images
without blocking or dropping master video frames using a threaded queue.
"""

import os
import cv2
import time
import queue
import threading
from datetime import datetime
from typing import Tuple, Union, Optional, Dict, Any
import numpy as np


SNAPSHOT_DIR = "alerts_snapshots"

# Ensure evidence storage folder exists immediately on import
os.makedirs(SNAPSHOT_DIR, exist_ok=True)


class ForensicStorageManager:
    """
    Thread-safe, non-blocking forensic snapshot manager.
    Queues crop and disk-write operations to a dedicated background worker
    thread so the master CCTV video capture loop never drops frames.
    """
    def __init__(self, output_dir: str = SNAPSHOT_DIR, max_queue_size: int = 128):
        self.output_dir = output_dir
        self.max_queue_size = max_queue_size
        self._ensure_dir()

        self._queue: queue.Queue = queue.Queue(maxsize=max_queue_size)
        self._stop_event = threading.Event()
        self._worker_thread = threading.Thread(
            target=self._process_queue,
            name="ForensicSnapshotWorker",
            daemon=True
        )
        self._worker_thread.start()
        print(f"[ForensicStorage] Storage manager initialized. Saving to '{self.output_dir}/'")

    def _ensure_dir(self) -> None:
        """Create storage directory if not present."""
        os.makedirs(self.output_dir, exist_ok=True)

    def _process_queue(self) -> None:
        """Background worker loop writing cropped snapshots to disk without blocking video pipeline."""
        while not self._stop_event.is_set():
            try:
                task = self._queue.get(timeout=0.2)
            except queue.Empty:
                continue

            try:
                self._save_crop_task(task)
            except Exception as e:
                print(f"[ForensicStorage] Error writing snapshot to disk: {e}")
            finally:
                self._queue.task_done()

    def _save_crop_task(self, task: Dict[str, Any]) -> None:
        """Execute image compression and write operation in background thread."""
        cropped_img = task["cropped_img"]
        file_path = task["file_path"]
        callback = task.get("callback")

        # Encode & write to disk
        success = cv2.imwrite(file_path, cropped_img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        if success:
            task["saved"] = True
            if callback:
                callback(file_path, task.get("metadata", {}))
        else:
            print(f"[ForensicStorage] Failed to write image: {file_path}")

    def crop_and_save(
        self,
        frame: np.ndarray,
        bbox: Union[Tuple[int, int, int, int], list],
        camera_id: str = "CAM-01",
        track_id: Optional[int] = None,
        class_name: str = "intruder",
        zone_status: str = "BREACH",
        anpr_plate: Optional[str] = None,
        padding_pct: float = 0.10,
        async_save: bool = True,
        callback = None
    ) -> str:
        """
        Crop intruder bounding box and save to timestamped file.
        
        :param frame: Master BGR video frame from OpenCV
        :param bbox: Bounding box [x1, y1, x2, y2] or (x, y, w, h)
        :param camera_id: Identifier of the source camera
        :param track_id: Object tracking ID
        :param class_name: Target class (person, vehicle, coyote, etc.)
        :param zone_status: Breach status (BREACH_CRITICAL, WARNING, BUFFER)
        :param anpr_plate: Optional license plate text if vehicle
        :param padding_pct: Context margin around bounding box (default 10%)
        :param async_save: If True, writes in background thread to guarantee 0 frame drops
        :param callback: Optional callback function called after async write succeeds
        :return: Relative path to saved snapshot file
        """
        if frame is None or frame.size == 0:
            raise ValueError("[ForensicStorage] Frame is empty or None.")

        h, w = frame.shape[:2]

        # Standardize bbox to [x1, y1, x2, y2]
        bx1, by1, bx2, by2 = bbox
        if bx2 <= bx1 or by2 <= by1:
            # Treated as (x, y, width, height)
            x, y, bw, bh = bx1, by1, bx2, by2
            bx1, by1, bx2, by2 = x, y, x + bw, y + bh

        # Add forensic context padding
        pad_x = int((bx2 - bx1) * padding_pct)
        pad_y = int((by2 - by1) * padding_pct)

        x1 = max(0, bx1 - pad_x)
        y1 = max(0, by1 - pad_y)
        x2 = min(w, bx2 + pad_x)
        y2 = min(h, by2 + pad_y)

        # Handle invalid bounds gracefully
        if x2 <= x1 or y2 <= y1:
            x1, y1, x2, y2 = 0, 0, w, h

        # Crop intruder image from frame (lightweight copy so frame can be reused)
        cropped_img = frame[y1:y2, x1:x2].copy()

        # Generate timestamped filename
        now = datetime.now()
        timestamp_str = now.strftime("%Y%m%d_%H%M%S_%f")
        track_str = f"_trk{track_id}" if track_id is not None else ""
        plate_str = f"_{anpr_plate}" if anpr_plate else ""
        safe_cam = camera_id.replace(" ", "_").replace("/", "_")
        filename = f"{safe_cam}_{class_name}{track_str}{plate_str}_{timestamp_str}.jpg"
        file_path = os.path.join(self.output_dir, filename).replace("\\", "/")

        task_data = {
            "cropped_img": cropped_img,
            "file_path": file_path,
            "callback": callback,
            "metadata": {
                "camera_id": camera_id,
                "timestamp": now.isoformat(),
                "track_id": track_id,
                "class_name": class_name,
                "zone_status": zone_status,
                "anpr_plate": anpr_plate,
                "bbox": [x1, y1, x2, y2]
            }
        }

        if async_save:
            try:
                # Non-blocking enqueue: takes < 0.05ms in Python!
                self._queue.put_nowait(task_data)
            except queue.Full:
                print("[ForensicStorage] Warning: Alert queue full, dropping oldest snapshot.")
                try:
                    self._queue.get_nowait()
                    self._queue.put_nowait(task_data)
                except Exception:
                    pass
        else:
            # Synchronous direct save
            self._save_crop_task(task_data)

        return file_path

    def flush(self) -> None:
        """Wait for all currently queued snapshots to finish saving to disk."""
        self._queue.join()

    def flush_and_stop(self) -> None:
        """Wait for pending snapshots to write to disk, then shut down worker thread."""
        self.flush()
        self._stop_event.set()
        self._worker_thread.join(timeout=3.0)
        print("[ForensicStorage] Flushed all snapshots and stopped worker.")


# Global default instance for convenience
_default_manager: Optional[ForensicStorageManager] = None


def get_storage_manager() -> ForensicStorageManager:
    global _default_manager
    if _default_manager is None:
        _default_manager = ForensicStorageManager()
    return _default_manager


def crop_and_save_intruder_snapshot(
    frame: np.ndarray,
    bbox: Union[Tuple[int, int, int, int], list],
    camera_id: str = "CAM-ALPHA-01",
    track_id: Optional[int] = None,
    class_name: str = "intruder",
    zone_status: str = "BREACH_CRITICAL",
    anpr_plate: Optional[str] = None,
    async_save: bool = True
) -> str:
    """
    Helper function that crops intruder bounding boxes from the frame and saves
    them with a timestamped filename without dropping master video frames.
    """
    manager = get_storage_manager()
    return manager.crop_and_save(
        frame=frame,
        bbox=bbox,
        camera_id=camera_id,
        track_id=track_id,
        class_name=class_name,
        zone_status=zone_status,
        anpr_plate=anpr_plate,
        async_save=async_save
    )


if __name__ == "__main__":
    # Quick self-test with a synthetic frame
    synthetic_frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    # Draw simulated background and intruder box
    synthetic_frame[:] = (40, 45, 40)
    cv2.rectangle(synthetic_frame, (350, 180), (450, 520), (0, 0, 255), -1)

    path = crop_and_save_intruder_snapshot(
        frame=synthetic_frame,
        bbox=(350, 180, 450, 520),
        camera_id="SECTOR-ALPHA",
        track_id=42,
        class_name="person",
        zone_status="RESTRICTED_BREACH"
    )
    print(f"[ForensicStorage] Snapshot scheduled to: {path}")
    get_storage_manager().flush_and_stop()
    print(f"[ForensicStorage] File exists on disk: {os.path.exists(path)}")
