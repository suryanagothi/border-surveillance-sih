import cv2
from frame_reader import FreshFrameReader
from perimeter_guard import PerimeterGuard

# Use 0 for webcam or your IP camera URL: "http://10.20.26.240:8080/video"
source = 0
reader = FreshFrameReader(source)
guard = PerimeterGuard()

print("Perimeter live preview active. Press 'q' to exit.")

while True:
    frame = reader.read_latest()
    if frame is None:
        break

    # Overlay Person 3's virtual boundary
    frame = guard.draw_zones(frame)

    cv2.imshow("Person 3 Integration Verification", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

reader.release()
cv2.destroyAllWindows()