import cv2
import threading
import time

class FreshFrameReader:
    def __init__(self, source=0):
        self.update_source(source)

    def update_source(self, source):
        self.stopped = True
        if hasattr(self, 'thread') and self.thread.is_alive():
            self.thread.join(timeout=0.5)
        if hasattr(self, 'cap') and self.cap.isOpened():
            self.cap.release()

        # Sanitize URL inputs for phone/IP cameras
        cleaned_source = str(source).strip()
        if cleaned_source.isdigit():
            source = int(cleaned_source)
        else:
            # Fix https to http (OpenCV FFmpeg doesn't parse https streams well)
            if cleaned_source.startswith("https://"):
                cleaned_source = "http://" + cleaned_source[8:]
            
            # If user entered an IP:port without a stream suffix (like /video or /shot.jpg), append /video
            if ":" in cleaned_source and not any(ext in cleaned_source for ext in ["/video", ".mp4", ".avi", "rtsp://", "http://"]):
                cleaned_source = "http://" + cleaned_source + "/video"
            elif cleaned_source.startswith("http://") and cleaned_source.count(":") == 1 and cleaned_source.count("/") == 2:
                cleaned_source = cleaned_source + "/video"
                
            source = cleaned_source

        self.source = source
        self.stopped = False
        self.latest_frame = None
        self.lock = threading.Lock()

        if isinstance(source, int):
            self.cap = cv2.VideoCapture(source, cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        self.thread = threading.Thread(target=self._capture_worker, daemon=True)
        self.thread.start()

    def _capture_worker(self):
        while not self.stopped:
            if not self.cap.isOpened():
                time.sleep(0.05)
                continue
            ret, frame = self.cap.read()
            if ret and frame is not None:
                with self.lock:
                    self.latest_frame = frame
            else:
                time.sleep(0.01)

    def read_latest(self):
        with self.lock:
            return self.latest_frame.copy() if self.latest_frame is not None else None

    def release(self):
        self.stopped = True
        if hasattr(self, 'cap') and self.cap.isOpened():
            self.cap.release()