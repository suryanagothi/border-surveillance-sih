import cv2
import time
from frame_reader import FreshFrameReader

def run_mock_pipeline(source):
    reader = FreshFrameReader(source)
    print("Pipeline harness active. Press 'q' to stop.")

    prev_time = time.time()

    while True:
        frame = reader.read_latest()
        if frame is None:
            break

        # Calculate live FPS
        curr_time = time.time()
        fps = 1.0 / (curr_time - prev_time)
        prev_time = curr_time

        # Overlay status telemetry
        h, w, _ = frame.shape
        cv2.putText(frame, f"PIPELINE INGESTION: ACTIVE | FPS: {fps:.1f}", 
                    (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.putText(frame, f"CAM_ID: BOP_SECTOR_04 | RES: {w}x{h}", 
                    (20, 75), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)

        # Mock virtual perimeter tripwire (Person 3 preview)
        cv2.line(frame, (0, int(h * 0.7)), (w, int(h * 0.7)), (0, 0, 255), 2)
        cv2.putText(frame, "[VIRTUAL TRIPWIRE RESTRICTED ZONE]", (20, int(h * 0.7) - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)

        cv2.imshow("Surveillance Master Pipeline Harness", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    reader.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    # Test with 0 or your IP camera string: "http://10.20.26.240:8080/video"
    run_mock_pipeline("http://10.20.26.240:8080/video")