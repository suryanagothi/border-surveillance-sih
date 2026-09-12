from frame_reader import FreshFrameReader
from perimeter_guard import PerimeterGuard

class SurveillanceMaster:
    def __init__(self, source):
        self.reader = FreshFrameReader(source)
        self.guard = PerimeterGuard()
        # To be integrated:
        # self.tracker = BorderDetectorTracker()   # Person 2
        # self.analytics = EdgeAnalytics()         # Person 4
        # self.logger = IncidentManager()          # Person 6

    def process_tick(self, is_night=False):
        frame = self.reader.read_latest()
        if frame is None:
            return None, False, []

        detections = []

        # 1. Overlay perimeter boundary on frame
        frame = self.guard.draw_zones(frame)

        # 2. Evaluate breaches
        detections, is_breach = self.guard.evaluate_breaches(detections)

        return frame, is_breach, detections

    def release(self):
        self.reader.release()