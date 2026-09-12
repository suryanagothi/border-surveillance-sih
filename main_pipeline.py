import cv2
import time
import os
from frame_reader import FreshFrameReader
from perimeter_guard import PerimeterGuard
from border_tracker import BorderDetectorTracker

# Ensure alert captures folder exists
os.makedirs("alerts", exist_ok=True)

class SurveillanceMaster:
    def __init__(self, source=0):
        print("[INIT] Initializing Camera Stream...")
        self.reader = FreshFrameReader(source)
        print("[INIT] Initializing Perimeter Geofence...")
        self.guard = PerimeterGuard()
        print("[INIT] Initializing Multi-Target Tracker...")
        self.tracker = BorderDetectorTracker()
        self.captured_tracks = set()

    def process_tick(self):
        frame = self.reader.read_latest()
        if frame is None:
            return None, False, []

        # 1. Multi-class detection (person, car, motorcycle, bus, truck)
        detections = self.tracker.process_frame(frame)

        # 2. Geofence evaluation (human anchors + vehicle tires)
        detections, is_breach = self.guard.evaluate_breaches(detections, frame.shape)

        # 3. Draw perimeter zone overlay
        frame = self.guard.draw_zones(frame)

        return frame, is_breach, detections

    def release(self):
        self.reader.release()

if __name__ == "__main__":
    # Use 0 for laptop webcam, or phone URL (e.g. "http://10.20.26.240:8080/video")
    pipeline = SurveillanceMaster(source=0)
    window_name = "SIH Border Surveillance System"
    cv2.namedWindow(window_name)

    print("\n[READY] Autonomous Border Surveillance Active. Press 'q' to stop.\n")

    while True:
        frame, is_breach, detections = pipeline.process_tick()
        if frame is None:
            continue

        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            status = det.get("zone_status", "CLEAR")
            track_id = det["track_id"]
            class_name = det.get("class_name", "target").upper()
            parts = det.get("breached_parts", [])

            # Draw skeletal keypoints if available (for human pose)
            for kpt in det.get("keypoints", []):
                kx, ky = int(kpt[0]), int(kpt[1])
                if kx > 0 and ky > 0:
                    cv2.circle(frame, (kx, ky), 4, (255, 255, 0), -1)

            # Build label: ID + CLASS + STATUS + (PARTS if human breach)
            if parts:
                label = f"ID:{track_id} {class_name} [{status}] ({', '.join(parts[:2])})"
            else:
                label = f"ID:{track_id} {class_name} [{status}]"

            color = (0, 0, 255) if status in ["BREACH", "LOITERING"] else (0, 255, 0)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, label, (x1, max(20, y1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)

            # Capture evidence snapshot on breach
            if status in ["BREACH", "LOITERING"] and track_id not in pipeline.captured_tracks:
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                scene_path = f"alerts/BREACH_{class_name}_ID{track_id}_{timestamp}.jpg"
                cv2.imwrite(scene_path, frame)
                print(f"[SECURITY ALERT] {class_name} breach logged: {scene_path}")
                pipeline.captured_tracks.add(track_id)

        # HUD Banner
        hud_text = "STATUS: BREACH DETECTED!" if is_breach else "STATUS: CLEAR"
        hud_color = (0, 0, 255) if is_breach else (0, 255, 0)
        cv2.putText(frame, hud_text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, hud_color, 2)

        cv2.imshow(window_name, frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    pipeline.release()
    cv2.destroyAllWindows()