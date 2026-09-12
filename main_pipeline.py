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

        # 1. Person 2: Real-time YOLOv8 detection & ByteTrack tracking
        detections = self.tracker.process_frame(frame)

        # 2. Person 3: Geofence boundary evaluation
        detections, is_breach = self.guard.evaluate_breaches(detections)

        # 3. Person 3: Overlay restricted zone polygon
        frame = self.guard.draw_zones(frame)

        return frame, is_breach, detections

    def release(self):
        self.reader.release()

if __name__ == "__main__":
    # Use 0 for webcam or IP stream: "http://10.20.26.240:8080/video"
    pipeline = SurveillanceMaster(source=0)
    window_name = "SIH Border Surveillance System (Person 1 + 2 + 3)"
    cv2.namedWindow(window_name)

    print("\n[READY] Autonomous Border Surveillance Active. Press 'q' to stop.\n")

    while True:
        frame, is_breach, detections = pipeline.process_tick()
        if frame is None:
            continue

        h, w, _ = frame.shape

        # Render detected targets and check breach logic
        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            status = det["zone_status"]
            track_id = det["track_id"]
            label = f"ID:{track_id} {det['class_name']} [{status}]"

            # Color coding: Red for Breach/Loitering, Green for Clear
            color = (0, 0, 255) if status in ["BREACH", "LOITERING"] else (0, 255, 0)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, label, (x1, max(20, y1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)

            # Automated evidence snapshot on breach
            if is_breach and track_id not in pipeline.captured_tracks:
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                scene_path = f"alerts/BREACH_ID{track_id}_{timestamp}.jpg"
                cv2.imwrite(scene_path, frame)
                print(f"[SECURITY ALERT] Intrusion logged. Full frame: {scene_path}")

                # Facial crop extraction
                crop = frame[max(0, y1):min(h, y2), max(0, x1):min(w, x2)]
                if crop.size > 0 and crop.shape[0] > 20 and crop.shape[1] > 20:
                    try:
                        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
                        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=3)
                        for (fx, fy, fw, fh) in faces:
                            face_crop = crop[fy:fy+fh, fx:fx+fw]
                            if face_crop.size > 0:
                                face_path = f"alerts/FACE_ID{track_id}_{timestamp}.jpg"
                                cv2.imwrite(face_path, face_crop)
                                print(f"[SECURITY ALERT] Suspect face snapshot: {face_path}")
                    except Exception as e:
                        pass

                pipeline.captured_tracks.add(track_id)

        # HUD Telemetry Banner
        hud_text = "STATUS: BREACH DETECTED!" if is_breach else "STATUS: CLEAR"
        hud_color = (0, 0, 255) if is_breach else (0, 255, 0)
        cv2.putText(frame, hud_text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, hud_color, 2)

        cv2.imshow(window_name, frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    pipeline.release()
    cv2.destroyAllWindows()
