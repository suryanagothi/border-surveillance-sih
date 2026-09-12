from ultralytics import YOLO


class BorderDetectorTracker:

    def __init__(self, model_path="yolov8n.pt"):
        self.model = YOLO(model_path)

        # Classes required for border surveillance
        self.allowed_classes = [0, 2, 3, 7]

    def process_frame(self, frame):

        results = self.model.track(
            frame,
            classes=self.allowed_classes,
            tracker="bytetrack.yaml",
            persist=True,
            verbose=False
        )

        detected_objects = []

        for result in results:

            if result.boxes is None:
                continue

            boxes = result.boxes.xyxy
            class_ids = result.boxes.cls
            confidences = result.boxes.conf
            track_ids = result.boxes.id

            if track_ids is None:
                continue

            for box, class_id, confidence, track_id in zip(
                boxes, class_ids, confidences, track_ids
            ):

                detected_objects.append({
                    "track_id": int(track_id),
                    "class_name": self.model.names[int(class_id)],
                    "confidence": float(confidence),
                    "bbox": box.int().tolist()
                })

        return detected_objects