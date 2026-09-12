import cv2
from frame_reader import FreshFrameReader

# 0 uses your laptop's built-in webcam
reader = FreshFrameReader("http://10.20.26.240:8080/video")

print("Stream started. Press 'q' on the video window to stop.")

while True:
    frame = reader.read_latest()
    if frame is None:
        break

    cv2.imshow("Person 1 - Real-Time Feed Check", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

reader.release()
cv2.destroyAllWindows()