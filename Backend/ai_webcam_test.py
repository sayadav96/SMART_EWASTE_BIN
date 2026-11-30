
import cv2
from pathlib import Path
from teachable_machine import TeachableMachine

# Locate project folders automatically
BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "AI_Model" / "keras_model.h5"
LABELS_PATH = BASE_DIR / "AI_Model" / "labels.txt"
IMAGE_PATH = BASE_DIR / "Backend" / "current_frame.jpg"

# Check model files
if not MODEL_PATH.exists() or not LABELS_PATH.exists():
    print("ERROR: AI model files not found!")
    raise SystemExit

# Display model labels
print("AI MODEL LABELS:")
print(LABELS_PATH.read_text())

# Load AI model
model = TeachableMachine(
    model_path=str(MODEL_PATH),
    labels_file_path=str(LABELS_PATH)
)

print("E-WASTE AI MODEL READY!")

# Start webcam
camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():
    print("Webcam not detected!")
    raise SystemExit

print("LIVE AI DETECTION STARTED")
print("Press Q to exit")

try:
    while True:
        ret, frame = camera.read()

        if not ret:
            print("Camera capture failed")
            break

        # Save frame for AI classification
        cv2.imwrite(str(IMAGE_PATH), frame)

        # Classify image
        result = model.classify_image(str(IMAGE_PATH))

        index = int(result["class_index"])
        confidence = float(result["class_confidence"])

        # Class mapping from your trained model
        if confidence < 0.80:
            label = "UNKNOWN OBJECT"
            color = (0, 255, 255)
        elif index == 0:
            label = "E-WASTE DETECTED"
            color = (0, 255, 0)
        else:
            label = "NON E-WASTE"
            color = (0, 0, 255)

        cv2.putText(
            frame, label, (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2
        )

        cv2.putText(
            frame,
            "Confidence: {:.1f}%".format(confidence * 100),
            (20, 80),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2
        )

        cv2.imshow("SMART E-WASTE BIN - AI DETECTION", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    camera.release()
    cv2.destroyAllWindows()
    print("AI CAMERA STOPPED")
