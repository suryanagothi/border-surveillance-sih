import cv2
import threading
import queue

class FreshFrameReader:
    def __init__(self, source):
        # source accepts: 0 (webcam), "video.mp4", or "http://192.168.x.x:8080/video"
        self.cap = cv2.VideoCapture(source)
        self.q = queue.Queue(maxsize=1)
        self.running = True
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                break
            # Discard previous stale frame to eliminate latency
            if not self.q.empty():
                try:
                    self.q.get_nowait()
                except queue.Empty:
                    pass
            self.q.put(frame)

    def read_latest(self):
        return self.q.get()

    def release(self):
        self.running = False
        self.cap.release()