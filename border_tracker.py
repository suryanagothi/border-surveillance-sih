from ultralytics import YOLO

class BorderDetectorTracker:
    def __init__(self, model_path="yolov8n.pt"):
        self.model = YOLO(model_path)
        # Class 0: person, 2: car, 3: motorcycle, 7: truck
        self.allowed_classes = [0, 2, 3, 7]

    def process_frame(self, frame):
        # Run ByteTrack inference with a lower detection threshold (0.35) for fast movements
        results = self.model.track(
            frame,
            classes=self.allowed_classes,
            tracker="bytetrack.yaml",
            persist=True,
            conf=0.35,
            verbose=False
        )

        detected_objects = []
        for result in results:
            if result.boxes is None or result.boxes.id is None:
                continue

            boxes = result.boxes.xyxy
            class_ids = result.boxes.cls
            confidences = result.boxes.conf
            track_ids = result.boxes.id

            for box, class_id, confidence, track_id in zip(boxes, class_ids, confidences, track_ids):
                detected_objects.append({
                    "track_id": int(track_id),
                    "class_name": self.model.names[int(class_id)],
                    "confidence": float(confidence),
                    "bbox": box.int().tolist()
                })

        return detected_objects