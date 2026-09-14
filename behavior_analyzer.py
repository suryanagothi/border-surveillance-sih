class BehaviorAnalyzer:
    @staticmethod
    def classify_posture(bbox):
        """
        Differentiates normal standing posture from crawling/prone infiltration.
        Standard human: aspect ratio (w/h) is typically ~0.3 to 0.5.
        Crawling/Prone: width exceeds height (aspect ratio > 1.0).
        """
        x1, y1, x2, y2 = bbox
        width = x2 - x1
        height = y2 - y1

        if height <= 0:
            return "UNKNOWN"

        aspect_ratio = width / float(height)

        if aspect_ratio >= 1.05:
            return "CRAWLING / PRONE INFILTRATION"
        elif aspect_ratio >= 0.75:
            return "CROUCHING / CONCEALED"
        return "UPRIGHT"