import cv2
import time
import os
import numpy as np

from frame_reader import FreshFrameReader
from border_tracker import BorderDetectorTracker
from perimeter_guard import PerimeterGuard
from incident_manager import IncidentManager
from edge_optics import enhance_night_frame

os.makedirs("alerts", exist_ok=True)
os.makedirs("alerts_snapshots", exist_ok=True)

class BorderSurveillanceMaster:
    def __init__(self, source=0, camera_id="cam-01"):
        self.camera_id = camera_id
        self.reader = FreshFrameReader(source)
        self.tracker = BorderDetectorTracker(pose_model_path="yolov8n-pose.pt")
        self.guard = PerimeterGuard(
            normalized_geofence=[[0.05, 0.20], [0.95, 0.20], [0.95, 0.90], [0.05, 0.90]],
            normalized_tripwire=[(0.05, 0.65), (0.95, 0.65)],
            loitering_threshold=5.0,
            min_breach_frames=15
        )
        self.incident_mgr = IncidentManager()
        self.logged_tracks = set()

    def tick(self):
        raw_frame = self.reader.read_latest()
        if raw_frame is None:
            return None, False, []

        # 1. Low-light CLAHE normalization
        enhanced_frame = enhance_night_frame(raw_frame)

        # 2. Track objects and analyze tactical posture (crawling/crouching)
        detections = self.tracker.process_frame(enhanced_frame)

        # 3. Vector tripwire and perimeter geofence evaluation
        detections, is_breach = self.guard.evaluate_breaches(detections, enhanced_frame.shape)

        # 4. Render perimeter boundaries
        annotated_frame = self.guard.draw_zones(enhanced_frame)

        # 5. Process forensic logging and C2 telemetry
        for det in detections:
            track_id = det["track_id"]
            status = det.get("zone_status", "CLEAR")
            threat = det.get("threat_tier", "NORMAL")
            posture = det.get("posture", "NORMAL")
            cls_name = det.get("class_name", "target")
            x1, y1, x2, y2 = det["bbox"]

            # Visual bounding boxes & skeletal indicators
            color = (0, 0, 255) if "P1" in threat or status in ["BREACH", "LOITERING"] else (0, 255, 0)
            if threat == "P3":
                color = (255, 200, 0)  # Fauna suppressed indicator

            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 2)
            label = f"ID:{track_id} {cls_name.upper()} [{posture}] - {threat}"
            cv2.putText(annotated_frame, label, (x1, max(20, y1 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.50, color, 2)

            # Draw tactical skeletal keypoints
            for pt in det.get("keypoints", []):
                if len(pt) >= 2 and pt[0] > 0 and pt[1] > 0:
                    cv2.circle(annotated_frame, (int(pt[0]), int(pt[1])), 3, (0, 255, 255), -1)

            # Automated Incident Dispatch (P1 / P2 Threats Only)
            if status in ["BREACH", "LOITERING"] and threat != "P3" and track_id not in self.logged_tracks:
                # Local SQLite + Disk Snapshot (Tier 1 BOP)
                self.incident_mgr.log_breach(
                    frame=raw_frame,
                    cam_id=self.camera_id,
                    tid=track_id,
                    cname=f"{cls_name}_{posture}",
                    zone="SECTOR_ALPHA_PERIMETER",
                    plate=None,
                    bbox=[x1, y1, x2, y2]
                )

                # Sub-kilobyte JSON Dispatch to HQ C2 Server (Tier 2 HQ)
                self.incident_mgr.send_c2_alert({
                    "cameraId": self.camera_id,
                    "type": f"{status}_{threat}",
                    "severity": "CRITICAL" if "P1" in threat else "WARNING",
                    "trackId": track_id,
                    "targetClass": cls_name,
                    "posture": posture,
                    "snapshotPath": f"alerts_snapshots/{self.camera_id}_{cls_name}_{track_id}.jpg"
                })
                self.logged_tracks.add(track_id)

        return annotated_frame, is_breach, detections

    def shutdown(self):
        self.reader.release()
        self.incident_mgr.shutdown()

if __name__ == "__main__":
    master = BorderSurveillanceMaster(source=0, camera_id="cam-01")
    cv2.namedWindow("SIH26187 Tactical Edge Defense")

    while True:
        frame, breach, dets = master.tick()
        if frame is None:
            time.sleep(0.01)
            continue

        cv2.imshow("SIH26187 Tactical Edge Defense", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    master.shutdown()
    cv2.destroyAllWindows()