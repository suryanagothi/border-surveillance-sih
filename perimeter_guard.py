import cv2
import numpy as np
import time

class PerimeterGuard:
    def __init__(self, zone=None, loitering_threshold=5.0):
        # Default boundary coordinates
        self.zone_coords = zone if zone is not None else [
            [100, 150],
            [600, 150],
            [600, 500],
            [100, 500]
        ]
        self.zone_polygon = np.array(self.zone_coords, dtype=np.int32)
        self.loitering_threshold = loitering_threshold

        self.track_start_time = {}
        self.inside_tracks = set()
        self.loitering_tracks = set()

    def evaluate_breaches(self, detections, frame_shape=None):
        current_time = time.time()
        current_tracks = set()
        is_breach = False

        # Scale geofence dynamically if frame resolution is high (e.g. 1080p phone stream)
        if frame_shape is not None:
            h, w = frame_shape[:2]
            if w > 800 and np.max(self.zone_polygon[:, 0]) < 700:
                scale_x = w / 640.0
                scale_y = h / 480.0
                self.zone_coords = [
                    [int(pt[0] * scale_x), int(pt[1] * scale_y)] for pt in self.zone_coords
                ]
                self.zone_polygon = np.array(self.zone_coords, dtype=np.int32)

        for det in detections:
            track_id = det["track_id"]
            current_tracks.add(track_id)

            x1, y1, x2, y2 = det["bbox"]
            center_x = int((x1 + x2) / 2)
            center_y = int((y1 + y2) / 2)

            # Test 5 distinct structural points: Feet, Center, Head, Left, Right
            test_anchors = [
                (center_x, int(y2)),        # Ground / Feet
                (center_x, center_y),       # Torso / Center of Mass
                (center_x, int(y1)),        # Head / Upper Body
                (int(x1), center_y),        # Left Boundary
                (int(x2), center_y)         # Right Boundary
            ]

            # Trigger breach if ANY body section crosses into the boundary
            inside_zone = any(
                cv2.pointPolygonTest(self.zone_polygon, pt, False) >= 0 
                for pt in test_anchors
            )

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

        # Purge disappeared tracks
        old_tracks = set(self.track_start_time.keys()) - current_tracks
        for track_id in old_tracks:
            self.track_start_time.pop(track_id, None)
            self.inside_tracks.discard(track_id)
            self.loitering_tracks.discard(track_id)

        return detections, is_breach

    def draw_zones(self, frame):
        # Draw translucent filled danger polygon
        overlay = frame.copy()
        cv2.fillPoly(overlay, [self.zone_polygon], (0, 0, 200))
        cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, frame)

        # Perimeter border outline
        cv2.polylines(frame, [self.zone_polygon], isClosed=True, color=(0, 0, 255), thickness=2)
        label_pos = (self.zone_polygon[0][0] + 10, max(30, self.zone_polygon[0][1] + 25))
        cv2.putText(frame, "ACTIVE PERIMETER GEOFENCE", label_pos,
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        return frame