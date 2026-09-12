import cv2
from border_tracker import BorderDetectorTracker


tracker = BorderDetectorTracker()

cap = cv2.VideoCapture("../sih_test.mp4")

while True:
    success, frame = cap.read()

    if not success:
        break

    objects = tracker.process_frame(frame)

    print(objects)

    cv2.imshow("P2 Tracking", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()