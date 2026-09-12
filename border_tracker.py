from ultralytics import YOLO

class BorderDetectorTracker:
    def __init__(self, model_path="yolov8n.pt"):
        self.model = YOLO(model_path)
        # Class IDs: 0: person, 2: car, 3: motorcycle, 5: bus, 7: truck
        self.target_classes = [0, 2, 3, 5, 7]

    def process_frame(self, frame):
        # Higher confidence (0.50) + iou threshold (0.6) stops ID jitter & false positives
        results = self.model.track(
            frame,
            classes=self.target_classes,
            tracker="bytetrack.yaml",
            persist=True,
            conf=0.50,
            iou=0.60,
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

            for box, cls_id, conf, trk_id in zip(boxes, class_ids, confidences, track_ids):
                name = self.model.names[int(cls_id)]
                b = box.int().tolist()
                x1, y1, x2, y2 = b
                w, h = (x2 - x1), (y2 - y1)

                is_vehicle = name in ["car", "motorcycle", "bus", "truck"]

                # Precision filter: A vehicle detection smaller than 60x60 pixels indoors is a false alarm
                if is_vehicle and (w < 60 or h < 60):
                    continue

                detected_objects.append({
                    "track_id": int(trk_id),
                    "class_name": name,
                    "confidence": float(conf),
                    "bbox": b,
                    "is_vehicle": is_vehicle
                })

        return detected_objects