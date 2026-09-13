import cv2
import numpy as np

_EASYOCR_READER = None
_MP_DETECTOR = None

def get_ocr_reader():
    global _EASYOCR_READER
    if _EASYOCR_READER is None:
        import easyocr
        # Set gpu=True if CUDA is configured
        _EASYOCR_READER = easyocr.Reader(["en"], gpu=False)
    return _EASYOCR_READER

def get_face_detector():
    global _MP_DETECTOR
    if _MP_DETECTOR is None:
        import mediapipe as mp
        _MP_DETECTOR = mp.solutions.face_detection.FaceDetection(
            model_selection=0,
            min_detection_confidence=0.5
        )
    return _MP_DETECTOR

def enhance_night_frame(image: np.ndarray) -> np.ndarray:
    """CLAHE Contrast Limited Adaptive Histogram Equalization for Night/IR Streams."""
    if image is None or image.size == 0:
        return image
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l_channel, a_channel, b_channel = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    enhanced_l = clahe.apply(l_channel)
    enhanced_lab = cv2.merge((enhanced_l, a_channel, b_channel))
    return cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)

def detect_faces(image: np.ndarray):
    detector = get_face_detector()
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    results = detector.process(rgb_image)
    faces = []

    if results.detections:
        height, width, _ = image.shape
        for detection in results.detections:
            box = detection.location_data.relative_bounding_box
            faces.append({
                "x": max(0, int(box.xmin * width)),
                "y": max(0, int(box.ymin * height)),
                "width": int(box.width * width),
                "height": int(box.height * height)
            })
    return faces

def detect_plate_text(image_input):
    reader = get_ocr_reader()
    results = reader.readtext(image_input)
    return [{"text": res[1], "confidence": float(res[2])} for res in results]