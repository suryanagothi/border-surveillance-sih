import cv2
import numpy as np
import time

class PerimeterGuard:
    def __init__(self, zone=None, loitering_threshold=4.0):
        # Top-left corner coordinates [X, Y]
        # Leaves the top 50px clear for HUD status banner
        self.zone_coords = zone if zone is not None else [
            [20, 60],
            [260, 60],
            [260, 240],
            [20, 240]
        ]
        self.zone_polygon = np.array(self.zone_coords, dtype=np.int32)
        self.loitering_threshold = loitering_threshold

        self.track_start_time = {}
        self.breach_consecutive_frames = {}

    def evaluate_breaches(self, detections, frame_shape=None):
        current_time = time.time()
        current_tracks = set()
        is_breach = False

        for det in detections:
            track_id = det["track_id"]
            current_tracks.add(track_id)

            x1, y1, x2, y2 = det["bbox"]
            center_x = int((x1 + x2) / 2)
            center_y = int((y1 + y2) / 2)

            inside_zone = False

            if det.get("is_vehicle", False):
                # Vehicles: strict ground tire line
                tire_left = (int(x1 + (x2 - x1) * 0.25), int(y2 - 5))
                tire_right = (int(x1 + (x2 - x1) * 0.75), int(y2 - 5))
                base_center = (center_x, int(y2 - 5))
                inside_zone = any(
                    cv2.pointPolygonTest(self.zone_polygon, pt, False) >= 0
                    for pt in [tire_left, tire_right, base_center]
                )
            else:
                # Humans: test feet, core, and head/upper chest
                anchors = [
                    (center_x, int(y2 - 5)),
                    (center_x, center_y),
                    (center_x, int(y1 + (y2 - y1) * 0.25))
                ]
                inside_zone = any(
                    cv2.pointPolygonTest(self.zone_polygon, pt, False) >= 0
                    for pt in anchors
                )

            # Require 3 consecutive frames inside the zone to eliminate phantom flickers
            if inside_zone:
                self.breach_consecutive_frames[track_id] = self.breach_consecutive_frames.get(track_id, 0) + 1
            else:
                self.breach_consecutive_frames[track_id] = 0

            # Verified breach confirmation
            if self.breach_consecutive_frames.get(track_id, 0) >= 3:
                is_breach = True
                if track_id not in self.track_start_time:
                    self.track_start_time[track_id] = current_time

                elapsed = current_time - self.track_start_time[track_id]
                det["zone_status"] = "LOITERING" if elapsed >= self.loitering_threshold else "BREACH"
            else:
                det["zone_status"] = "CLEAR"
                if self.breach_consecutive_frames.get(track_id, 0) == 0:
                    self.track_start_time.pop(track_id, None)

        # Cleanup lost tracks
        for tid in set(self.breach_consecutive_frames.keys()) - current_tracks:
            self.breach_consecutive_frames.pop(tid, None)
            self.track_start_time.pop(tid, None)

        return detections, is_breach

    def draw_zones(self, frame):
        overlay = frame.copy()
        cv2.fillPoly(overlay, [self.zone_polygon], (0, 0, 180))
        cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, frame)

        cv2.polylines(frame, [self.zone_polygon], isClosed=True, color=(0, 0, 255), thickness=2)
        cv2.putText(frame, "ZONE: SECTOR A", (self.zone_polygon[0][0] + 8, self.zone_polygon[0][1] + 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
        return frame