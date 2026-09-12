from frame_reader import FreshFrameReader

class SurveillanceMaster:
    def __init__(self, source):
        self.reader = FreshFrameReader(source)
        # Teammate modules will be initialized here once their branches are merged:
        # self.tracker = BorderDetectorTracker()   # Person 2
        # self.guard = PerimeterGuard()             # Person 3
        # self.analytics = EdgeAnalytics()         # Person 4
        # self.logger = IncidentManager()          # Person 6

    def process_tick(self, is_night=False):
        frame = self.reader.read_latest()
        if frame is None:
            return None, False, []

        detections = []
        is_breach = False

        # Future pipeline hooks:
        # 1. Person 4: frame = self.analytics.enhance_night_frame(frame)
        # 2. Person 2: detections = self.tracker.process_frame(frame)
        # 3. Person 3: detections, is_breach = self.guard.evaluate_breaches(detections)
        # 4. Person 6: logs = self.logger.get_recent_logs()

        return frame, is_breach, detections

    def release(self):
        self.reader.release()