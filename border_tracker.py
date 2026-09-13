from ultralytics import YOLO

class BorderDetectorTracker:
    def __init__(self, model_path="yolov8n.pt"):
        # Load standard multi-class COCO detector (detects both humans and vehicles)
        self.model = YOLO(model_path)
        # 0: person, 2: car, 3: motorcycle, 5: bus, 7: truck
        self.target_classes = [0, 2, 3, 5, 7]

    def process_frame(self, frame):
        results = self.model.track(
            frame,
            classes=self.target_classes,
            tracker="bytetrack.yaml",
            persist=True,
            conf=0.30,  # Lower threshold ensures parked/night vehicles are detected
            iou=0.50,
            imgsz=640,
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
                c_id = int(cls_id)
                name = self.model.names[c_id]
                b = box.int().tolist()
                x1, y1, x2, y2 = b
                w, h = (x2 - x1), (y2 - y1)

                is_vehicle = name in ["car", "motorcycle", "bus", "truck"]

                # Aspect ratio check for human crawling postures
                posture = "UPRIGHT"
                if c_id == 0 and w > 0 and (h / float(w)) < 0.75:
                    posture = "CRAWLING"

                detected_objects.append({
                    "track_id": int(trk_id),
                    "class_name": name,
                    "confidence": float(conf),
                    "bbox": b,
                    "is_vehicle": is_vehicle,
                    "posture": posture
                })

        return detected_objects
