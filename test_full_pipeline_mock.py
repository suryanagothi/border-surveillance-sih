import cv2
import time
import numpy as np
from frame_reader import FreshFrameReader

# ==========================================
# MOCK MODULES (Simulating Persons 2, 3, 4, 6)
# ==========================================

class MockBorderTracker:
    """Simulates Person 2: YOLOv8 + ByteTrack"""
    def __init__(self):
        self.tick = 0

    def process_frame(self, frame):
        self.tick += 1
        h, w, _ = frame.shape
        # Simulate a target walking horizontally across the frame
        pos_x = int((self.tick * 6) % (w - 120)) + 30
        pos_y = int(h * 0.65)
        
        return [{
            "camera_id": "BOP_SECTOR_04",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "track_id": 101,
            "class_name": "person",
            "confidence": 0.92,
            "bbox": [pos_x, pos_y - 80, pos_x + 60, pos_y + 40],
            "zone_status": "CLEAR",
            "face_detected": False,
            "anpr_plate": None
        }]

class MockPerimeterGuard:
    """Simulates Person 3: Virtual Polygon & Loitering Check"""
    def __init__(self):
        # Define virtual restricted boundary along the bottom half
        self.zone_polygon = np.array([
            [0, 280], [640, 280], [640, 480], [0, 480]
        ], np.int32)
        self.loiter_start = None

    def evaluate_breaches(self, frame, detections):
        h, w, _ = frame.shape
        # Dynamic polygon scaling to frame resolution
        poly = np.array([[0, int(h * 0.6)], [w, int(h * 0.6)], [w, h], [0, h]], np.int32)
        cv2.polylines(frame, [poly], isClosed=True, color=(0, 0, 255), thickness=2)
        cv2.putText(frame, "[RESTRICTED BORDER ZONE]", (30, int(h * 0.6) - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        is_breach = False
        current_time = time.time()

        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            foot_x, foot_y = int((x1 + x2) / 2), int(y2)

            # Check if feet anchor touches restricted zone
            inside = cv2.pointPolygonTest(poly, (foot_x, foot_y), False) >= 0

            if inside:
                if self.loiter_start is None:
                    self.loiter_start = current_time
                elapsed = current_time - self.loiter_start

                if elapsed > 3.0:
                    det["zone_status"] = "BREACH"
                    is_breach = True
                else:
                    det["zone_status"] = "LOITERING"
            else:
                self.loiter_start = None
                det["zone_status"] = "CLEAR"

        return frame, detections, is_breach

class MockEdgeAnalytics:
    """Simulates Person 4: Low-light / Identity checks"""
    def enhance_night_frame(self, frame):
        # CLAHE contrast enhancement
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)
        return cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)

    def analyze_crop(self, crop, class_name):
        if class_name == "person":
            return {"face_detected": True, "anpr_plate": None}
        return {"face_detected": False, "anpr_plate": "DEF-BORDER-01"}

class MockIncidentManager:
    """Simulates Person 6: SQLite / Forensic Logging"""
    def __init__(self):
        self.logs = []

    def log_event(self, det):
        log_entry = f"[{det['timestamp']}] ALERT: {det['class_name'].upper()} ID #{det['track_id']} -> {det['zone_status']}"
        self.logs.append(log_entry)
        if len(self.logs) > 4:
            self.logs.pop(0)

    def get_logs(self):
        return self.logs

# ==========================================
# MASTER PIPELINE TEST HARNESS
# ==========================================

def run_pipeline():
    # Use 0 for webcam, or your phone IP: "http://10.20.26.240:8080/video"
    source = 0  
    reader = FreshFrameReader(source)
    
    tracker = MockBorderTracker()
    guard = MockPerimeterGuard()
    analytics = MockEdgeAnalytics()
    logger = MockIncidentManager()

    print("Master pipeline simulation starting. Press 'q' to quit.")
    prev_time = time.time()

    while True:
        frame = reader.read_latest()
        if frame is None:
            break

        # Live FPS
        curr_time = time.time()
        fps = 1.0 / (curr_time - prev_time)
        prev_time = curr_time

        # 1. Detection & Tracking (Person 2)
        detections = tracker.process_frame(frame)

        # 2. Perimeter Guard (Person 3)
        frame, detections, is_breach = guard.evaluate_breaches(frame, detections)

        # 3. Analytics & Logging (Person 4 & 6)
        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            crop = frame[max(0, y1):y2, max(0, x1):x2]
            
            # Identity enrichment
            if crop.size > 0:
                attrs = analytics.analyze_crop(crop, det["class_name"])
                det.update(attrs)

            # Draw target bounding box
            color = (0, 255, 0) if det["zone_status"] == "CLEAR" else (0, 165, 255) if det["zone_status"] == "LOITERING" else (0, 0, 255)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, f"ID:{det['track_id']} {det['class_name']} [{det['zone_status']}]", 
                        (x1, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

            if is_breach:
                logger.log_event(det)

        # 4. HUD Telemetry & Live Alert Banner
        cv2.putText(frame, f"C2 MASTER PIPELINE | FPS: {fps:.1f}", (20, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        if is_breach:
            cv2.putText(frame, "!!! PERIMETER BREACH ACTIVE !!!", (20, 70),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        # Display mock incident feed
        y_offset = 110
        for log in logger.get_logs():
            cv2.putText(frame, log, (20, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
            y_offset += 20

        cv2.imshow("SIH26187 Master Pipeline - End-to-End Simulation", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    reader.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    run_pipeline()