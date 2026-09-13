import cv2
import easyocr
import mediapipe as mp


def enhance_night_frame(image):
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)

    l_channel, a_channel, b_channel = cv2.split(lab)

    clahe = cv2.createCLAHE(
        clipLimit=3.0,
        tileGridSize=(8, 8)
    )

    enhanced_l = clahe.apply(l_channel)

    enhanced_lab = cv2.merge(
        (enhanced_l, a_channel, b_channel)
    )

    return cv2.cvtColor(
        enhanced_lab,
        cv2.COLOR_LAB2BGR
    )


def detect_faces(image):
    with mp.solutions.face_detection.FaceDetection(
        model_selection=0,
        min_detection_confidence=0.5
    ) as detector:

        rgb_image = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2RGB
        )

        results = detector.process(rgb_image)

        faces = []

        if results.detections:
            height, width, _ = image.shape

            for detection in results.detections:

                box = detection.location_data.relative_bounding_box

                x = int(box.xmin * width)
                y = int(box.ymin * height)

                box_width = int(box.width * width)
                box_height = int(box.height * height)

                faces.append({
                    "x": x,
                    "y": y,
                    "width": box_width,
                    "height": box_height
                })

        return faces


def detect_plate_text(image_path):

    reader = easyocr.Reader(["en"])

    results = reader.readtext(image_path)

    plate_results = []

    for result in results:

        plate_results.append({
            "text": result[1],
            "confidence": float(result[2])
        })

    return plate_results
```[cite: 3]

---

### 2. Create `main.py`
Create a file named `main.py`[cite: 5] to test the full pipeline integration:

```python
import cv2

from edge_optics import (
    enhance_night_frame,
    detect_faces,
    detect_plate_text
)


# ==============================
# EDGE ANALYTICS
# ==============================

# Load face image
image = cv2.imread("face.jpg")

if image is None:

    print("ERROR: face.jpg not found")

else:

    # ------------------------------
    # 1. Night Image Enhancement
    # ------------------------------

    enhanced_image = enhance_night_frame(image)


    # ------------------------------
    # 2. Face Detection
    # ------------------------------

    faces = detect_faces(enhanced_image)


    # Draw face boxes
    for face in faces:

        x = face["x"]
        y = face["y"]
        width = face["width"]
        height = face["height"]

        cv2.rectangle(
            enhanced_image,
            (x, y),
            (x + width, y + height),
            (0, 255, 0),
            2
        )


    # ------------------------------
    # 3. License Plate OCR
    # ------------------------------

    plate_results = detect_plate_text("plate.jpg")


    # ------------------------------
    # 4. Clean Result
    # ------------------------------

    result = {
        "face_count": len(faces),
        "license_plate": None,
        "confidence": 0.0
    }


    if plate_results:

        best_plate = max(
            plate_results,
            key=lambda plate: plate["confidence"]
        )

        result["license_plate"] = best_plate["text"]

        result["confidence"] = round(
            best_plate["confidence"],
            2
        )


    # ------------------------------
    # 5. Display Result
    # ------------------------------

    print()
    print("===== EDGE ANALYTICS RESULT =====")

    print("Face Count:", result["face_count"])

    print(
        "License Plate:",
        result["license_plate"]
    )

    print(
        "Confidence:",
        result["confidence"]
    )

    print("=================================")


    # ------------------------------
    # 6. Display Enhanced Image
    # ------------------------------

    cv2.imshow(
        "Edge Analytics",
        enhanced_image
    )

    cv2.waitKey(0)

    cv2.destroyAllWindows()
```[cite: 5]

---

Make sure you also have your test images (`face.jpg`, `plate.jpg`, and `night.jpg`) in your working directory if you want to run local tests. Once these are saved, you can push them directly to `feature/p4-analytics` using:

```cmd
git add .
git commit -m "Add edge optics, facial detection, and OCR analytics module"
git push origin feature/p4-analytics