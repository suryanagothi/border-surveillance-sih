import cv2
import time
import os
from frame_reader import FreshFrameReader
from perimeter_guard import PerimeterGuard
from border_tracker import BorderDetectorTracker

# Ensure evidence directory exists
os.makedirs("alerts", exist_ok=True)

# OpenCV frontal face detector
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

class SurveillanceMaster:
    def __init__(self, source=0):
        print("[INIT] Starting Frame Ingestion...")
        self.reader = FreshFrameReader(source)
        print("[INIT] Loading Perimeter Geofence...")
        self.guard = PerimeterGuard()
        print("[INIT] Initializing YOLOv8 & ByteTracker...")
        self.tracker = BorderDetectorTracker()
        self.captured_tracks = set()

    def process_tick(self):
        frame = self.reader.read_latest()
        if frame is None:
            return None, False, []

        # 1. Real-time YOLOv8 detection & ByteTrack tracking
        detections = self.tracker.process_frame(frame)

        # 2. Geofence boundary evaluation
        detections, is_breach = self.guard.evaluate_breaches(detections)

        # 3. Overlay restricted zone polygon
        frame = self.guard.draw_zones(frame)

        return frame, is_breach, detections

    def release(self):
        self.reader.release()

if __name__ == "__main__":
    # Source 0 targets the laptop's built-in webcam
    pipeline = SurveillanceMaster(source=0)
    window_name = "SIH Border Surveillance System"
    cv2.namedWindow(window_name)

    print("\n[READY] Autonomous Border Surveillance Active. Press 'q' to stop.\n")

    while True:
        frame, is_breach, detections = pipeline.process_tick()
        if frame is None:
            continue

        h, w, _ = frame.shape

        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            status = det["zone_status"]
            track_id = det["track_id"]
            label = f"ID:{track_id} {det['class_name']} [{status}]"

            color = (0, 0, 255) if status in ["BREACH", "LOITERING"] else (0, 255, 0)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, label, (x1, max(20, y1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)

            if is_breach and track_id not in pipeline.captured_tracks:
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                scene_path = f"alerts/BREACH_ID{track_id}_{timestamp}.jpg"
                cv2.imwrite(scene_path, frame)
                print(f"[SECURITY ALERT] Intrusion logged: {scene_path}")
                pipeline.captured_tracks.add(track_id)

        hud_text = "STATUS: BREACH DETECTED!" if is_breach else "STATUS: CLEAR"
        hud_color = (0, 0, 255) if is_breach else (0, 255, 0)
        cv2.putText(frame, hud_text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, hud_color, 2)

        cv2.imshow(window_name, frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    pipeline.release()
    cv2.destroyAllWindows()