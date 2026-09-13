import cv2
import threading
import time
import os
import numpy as np

class FreshFrameReader:
    def __init__(self, source=0):
        self.update_source(source)

    def update_source(self, source):
        self.stopped = True
        if hasattr(self, 'thread') and self.thread.is_alive():
            self.thread.join(timeout=0.5)
        if hasattr(self, 'cap') and self.cap.isOpened():
            self.cap.release()

        # Sanitize source input
        cleaned_source = str(source).strip()
        if cleaned_source.isdigit():
            source = int(cleaned_source)
        else:
            if cleaned_source.startswith("https://"):
                cleaned_source = "http://" + cleaned_source[8:]
            
            if ":" in cleaned_source and not any(ext in cleaned_source for ext in ["/video", ".mp4", ".avi", "rtsp://", "http://"]):
                cleaned_source = "http://" + cleaned_source + "/video"
            elif cleaned_source.startswith("http://") and cleaned_source.count(":") == 1 and cleaned_source.count("/") == 2:
                cleaned_source = cleaned_source + "/video"
                
            source = cleaned_source

        self.source = source
        self.stopped = False
        self.latest_frame = None
        self.lock = threading.Lock()

        # OS-aware capture backend (DirectShow for Windows, default for Linux/Jetson)
        if isinstance(source, int):
            backend = cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_ANY
            self.cap = cv2.VideoCapture(source, backend)
        else:
            self.cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        self.thread = threading.Thread(target=self._capture_worker, daemon=True)
        self.thread.start()

    def _capture_worker(self):
        # Determine target frame duration from source FPS
        fps = self.cap.get(cv2.CAP_PROP_FPS)
        frame_interval = (1.0 / fps) if (fps and fps > 0 and fps < 120) else 0.033

        while not self.stopped:
            if not self.cap.isOpened():
                time.sleep(0.05)
                continue

            t_start = time.time()
            ret, frame = self.cap.read()

            if ret and frame is not None:
                # Pre-downscale high-resolution video directly in worker to eliminate UI lag
                h, w = frame.shape[:2]
                if w > 854:
                    frame = cv2.resize(frame, (854, 480), interpolation=cv2.INTER_AREA)

                with self.lock:
                    self.latest_frame = frame
            else:
                # Loop video files continuously on reach-end
                if not isinstance(self.source, int):
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                time.sleep(0.01)
                continue

            # Throttle file playback to match original recording speed
            if not isinstance(self.source, int):
                elapsed = time.time() - t_start
                delay = frame_interval - elapsed
                if delay > 0:
                    time.sleep(delay)

    def read_latest(self):
        with self.lock:
            return self.latest_frame.copy() if self.latest_frame is not None else None

    def release(self):
        self.stopped = True
        if hasattr(self, 'cap') and self.cap.isOpened():
            self.cap.release()


def check_camera_health(frame: np.ndarray):
    """
    Returns (is_healthy: bool, tamper_reason: str)
    Detects spray paint, camera blackouts, and laser dazzlers.
    """
    if frame is None or frame.size == 0:
        return False, "FEED_LOST_NO_SIGNAL"

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    mean_val = float(np.mean(gray))
    variance = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    if mean_val < 12.0:
        return False, "TAMPER_LENS_OCCLUDED_BLACKOUT"
    if mean_val > 245.0:
        return False, "TAMPER_SENSOR_DAZZLED_LASER"
    if variance < 15.0:
        return False, "TAMPER_LENS_SPRAYED_BLUR"

    return True, "HEALTHY"