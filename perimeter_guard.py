import time
import cv2
import numpy as np

class PerimeterGuard:
    def __init__(self, zone=None, loitering_threshold=5.0):
        # Default restricted zone if none provided
        if zone is None:
            self.zone_coords = [
                [100, 200],
                [500, 200],
                [500, 450],
                [100, 450]
            ]
        else:
            self.zone_coords = zone

        self.zone_polygon = np.array(self.zone_coords, dtype=np.int32)
        self.loitering_threshold = loitering_threshold

        self.track_start_time = {}
        self.inside_tracks = set()
        self.loitering_tracks = set()

    def evaluate_breaches(self, detections):
        """
        Evaluates track coordinates against the restricted boundary.
        Returns: (updated_detections, is_breach)
        """
        current_time = time.time()
        current_tracks = set()
        is_breach = False

        for det in detections:
            track_id = det["track_id"]
            current_tracks.add(track_id)

            x1, y1, x2, y2 = det["bbox"]

            # Bottom-center anchor (feet position)
            center_x = int((x1 + x2) / 2)
            center_y = int((y1 + y2) / 2)

            # Native OpenCV polygon test (>= 0 means on edge or inside)
            inside_zone = cv2.pointPolygonTest(self.zone_polygon, (center_x, center_y), False) >= 0

            if inside_zone:
                is_breach = True
                if track_id not in self.track_start_time:
                    self.track_start_time[track_id] = current_time

                elapsed = current_time - self.track_start_time[track_id]

                if elapsed >= self.loitering_threshold:
                    det["zone_status"] = "LOITERING"
                else:
                    det["zone_status"] = "BREACH"
            else:
                det["zone_status"] = "CLEAR"
                self.track_start_time.pop(track_id, None)
                self.inside_tracks.discard(track_id)
                self.loitering_tracks.discard(track_id)

        # Cleanup disappeared tracks
        old_tracks = set(self.track_start_time.keys()) - current_tracks
        for track_id in old_tracks:
            self.track_start_time.pop(track_id, None)
            self.inside_tracks.discard(track_id)
            self.loitering_tracks.discard(track_id)

        return detections, is_breach

    def draw_zones(self, frame):
        """Visual overlay of restricted boundary for the master pipeline display"""
        cv2.polylines(frame, [self.zone_polygon], isClosed=True, color=(0, 0, 255), thickness=2)
        label_pos = (self.zone_polygon[0][0] + 10, self.zone_polygon[0][1] + 25)
        cv2.putText(frame, "RESTRICTED BORDER ZONE", label_pos,
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        return frame