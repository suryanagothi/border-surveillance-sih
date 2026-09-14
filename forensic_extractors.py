import cv2
import re
import easyocr

class ForensicAnalyzer:
    def __init__(self):
        # Initialize OCR for plate reading
        try:
            self.reader = easyocr.Reader(['en'], gpu=False, verbose=False)
        except Exception:
            self.reader = None

        # Resolve CascadeClassifier across OpenCV namespace variations
        self.face_cascade = None
        cascade_cls = getattr(cv2, 'CascadeClassifier', None) or getattr(getattr(cv2, 'objdetect', None), 'CascadeClassifier', None)

        if cascade_cls is not None:
            cascade_path = getattr(cv2.data, 'haarcascades', '') + 'haarcascade_frontalface_default.xml'
            classifier = cascade_cls(cascade_path)
            if not classifier.empty():
                self.face_cascade = classifier

    def extract_face(self, person_crop):
        """Detects and returns the face crop, or None if unavailable."""
        if self.face_cascade is None or person_crop is None or person_crop.size == 0:
            return None
        try:
            gray = cv2.cvtColor(person_crop, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(
                gray, scaleFactor=1.15, minNeighbors=4, minSize=(30, 30)
            )
            for (fx, fy, fw, fh) in faces:
                return person_crop[fy:fy+fh, fx:fx+fw]
        except Exception:
            pass
        return None

    def read_license_plate(self, vehicle_crop):
        """Locates and reads vehicle license plate text using EasyOCR."""
        if self.reader is None or vehicle_crop is None or vehicle_crop.size == 0:
            return "UNREADABLE"

        vh, vw = vehicle_crop.shape[:2]
        plate_roi = vehicle_crop[int(vh * 0.4):vh, 0:vw]

        try:
            results = self.reader.readtext(plate_roi, detail=0)
            plate_text = "".join(results).replace(" ", "").upper()
            cleaned = re.sub(r'[^A-Z0-9]', '', plate_text)
            return cleaned if len(cleaned) >= 4 else "UNREADABLE"
        except Exception:
            return "UNREADABLE"