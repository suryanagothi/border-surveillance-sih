# Central JSON Contract for SIH26187 Pipeline
DETECTION_SCHEMA = {
    "camera_id": "BOP_SECTOR_04",
    "timestamp": "2026-09-12T19:26:00Z",
    "track_id": 101,
    "class_name": "person",        # "person", "car", "truck"
    "confidence": 0.89,
    "bbox": [100, 150, 240, 420],  # [x1, y1, x2, y2]
    "zone_status": "CLEAR",         # "CLEAR", "LOITERING", "BREACH"
    "face_detected": True,         # Handled by Person 4
    "anpr_plate": None             # Handled by Person 4 (e.g., "AP16CZ4021")
}