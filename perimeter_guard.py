import cv2
import numpy as np
import time

class PerimeterGuard:
    def __init__(self, normalized_geofence=None, loitering_threshold=3.0, min_breach_frames=5):
        # Left-Bottom corner (0.0 to 1.0 normalized)
        # X: 2% to 50% (Left Half), Y: 52% to 96% (Bottom Half)
        self.norm_zone = normalized_geofence if normalized_geofence else [
            [0.02, 0.52],  # Top-Left (Mid-left of screen)
            [0.50, 0.52],  # Top-Right (Center of screen)
            [0.50, 0.96],  # Bottom-Right (Bottom-center)
            [0.02, 0.96]   # Bottom-Left (Bottom-left margin)
        ]

        self.loitering_threshold = loitering_threshold
        self.min_breach_frames = min_breach_frames

        self.track_start_time = {}
        self.breach_consecutive_frames = {}

    def evaluate_breaches(self, detections, frame_shape):
        h, w = frame_shape[:2]
        poly = np.array([[int(p[0] * w), int(p[1] * h)] for p in self.norm_zone], dtype=np.int32)

        current_time = time.time()
        current_tracks = set()
        is_breach = False

        for det in detections:
            track_id = det["track_id"]
            current_tracks.add(track_id)
            x1, y1, x2, y2 = det["bbox"]
            center_x = int((x1 + x2) / 2)
            center_y = int((y1 + y2) / 2)

            # Ground contact anchor testing
            if det.get("is_vehicle", False):
                anchors = [
                    (int(x1 + (x2 - x1) * 0.25), int(y2 - 5)),
                    (int(x1 + (x2 - x1) * 0.75), int(y2 - 5)),
                    (center_x, int(y2 - 5))
                ]
            else:
                anchors = [
                    (center_x, int(y2 - 4)),
                    (center_x, center_y)
                ]

            # Check if any anchor point is within the red polygon
            in_poly = any(cv2.pointPolygonTest(poly, pt, False) >= 0 for pt in anchors)

            if in_poly:
                self.breach_consecutive_frames[track_id] = self.breach_consecutive_frames.get(track_id, 0) + 1
            else:
                self.breach_consecutive_frames[track_id] = 0

            # Verified breach confirmation
            if self.breach_consecutive_frames.get(track_id, 0) >= self.min_breach_frames:
                is_breach = True
                if track_id not in self.track_start_time:
                    self.track_start_time[track_id] = current_time

                elapsed = current_time - self.track_start_time[track_id]
                det["zone_status"] = "LOITERING" if elapsed >= self.loitering_threshold else "BREACH"
            else:
                det["zone_status"] = "CLEAR"

        # Cleanup expired tracks
        for tid in set(self.breach_consecutive_frames.keys()) - current_tracks:
            self.breach_consecutive_frames.pop(tid, None)
            self.track_start_time.pop(tid, None)

        return detections, is_breach

    def draw_zones(self, frame):
        h, w = frame.shape[:2]
        poly = np.array([[int(p[0] * w), int(p[1] * h)] for p in self.norm_zone], dtype=np.int32)

        overlay = frame.copy()
        cv2.fillPoly(overlay, [poly], (0, 0, 180))
        cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, frame)
        cv2.polylines(frame, [poly], isClosed=True, color=(0, 0, 255), thickness=2)
        cv2.putText(frame, "RESTRICTED SECTOR [ZONE A]", (poly[0][0] + 8, poly[0][1] + 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)
        return frame