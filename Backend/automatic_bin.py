
import cv2
import serial
import time
from pathlib import Path
from teachable_machine import TeachableMachine

# --------------------------------
# PROJECT FILE LOCATIONS
# --------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "AI_Model" / "keras_model.h5"
LABELS_PATH = BASE_DIR / "AI_Model" / "labels.txt"
IMAGE_PATH = BASE_DIR / "Backend" / "current_frame.jpg"

# --------------------------------
# SETTINGS
# --------------------------------

COM_PORT = "COM5"
BAUD_RATE = 115200

CONFIDENCE_LIMIT = 0.80
OPEN_TIME = 5
REQUIRED_DETECTIONS = 2

# Model mapping:
# Index 0 = E-Waste
# Index 1 = Non-E-Waste

# --------------------------------
# LOAD AI MODEL
# --------------------------------

print("Loading E-Waste AI model...")

model = TeachableMachine(
    model_path=str(MODEL_PATH),
    labels_file_path=str(LABELS_PATH)
)

print("AI MODEL READY!")

print("Model labels:")
print(LABELS_PATH.read_text())

# --------------------------------
# CONNECT ESP32
# --------------------------------

print("Connecting to ESP32...")

esp32 = serial.Serial(
    COM_PORT,
    BAUD_RATE,
    timeout=1
)

time.sleep(2)
esp32.reset_input_buffer()

def send_command(command):
    esp32.write((command + "\n").encode())
    print("ESP32 COMMAND:", command)

send_command("CLOSE")

# --------------------------------
# START WEBCAM
# --------------------------------

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():
    print("WEBCAM NOT DETECTED!")
    esp32.close()
    raise SystemExit

print("SMART E-WASTE BIN STARTED")
print("Press Q to exit")

# --------------------------------
# AUTOMATIC CONTROL
# --------------------------------

ewaste_count = 0
bin_open = False
triggered = False
open_start_time = 0

try:
    while True:

        ret, frame = camera.read()

        if not ret:
            print("Camera capture failed")
            break

        cv2.imwrite(str(IMAGE_PATH), frame)

        result = model.classify_image(str(IMAGE_PATH))

        index = int(result["class_index"])
        confidence = float(result["class_confidence"])

        if confidence < CONFIDENCE_LIMIT:
            label = "UNKNOWN OBJECT"
            color = (0, 255, 255)
            ewaste_count = 0

        elif index == 0:
            label = "E-WASTE DETECTED"
            color = (0, 255, 0)
            ewaste_count += 1

        else:
            label = "NON E-WASTE"
            color = (0, 0, 255)
            color_status = "CLOSED"
            ewaste_count = 0
            triggered = False

        # Open only after stable E-waste detection
        if (ewaste_count >= REQUIRED_DETECTIONS
                and not bin_open
                and not triggered):

            send_command("OPEN")
            bin_open = True
            triggered = True
            open_start_time = time.time()

        # Automatically close after 5 seconds
        if bin_open and time.time() - open_start_time >= OPEN_TIME:
            send_command("CLOSE")
            bin_open = False

        # Display bin status
        bin_status = "OPEN" if bin_open else "CLOSED"

        cv2.putText(
            frame, label, (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8, color, 2
        )

        cv2.putText(
            frame,
            "Confidence: {:.1f}%".format(confidence * 100),
            (20, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7, color, 2
        )

        cv2.putText(
            frame,
            "BIN STATUS: " + bin_status,
            (20, 120),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8, (255, 255, 0), 2
        )

        cv2.imshow("SMART E-WASTE COLLECTION BIN", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    if esp32.is_open:
        send_command("CLOSE")
        time.sleep(0.3)
        esp32.close()

    camera.release()
    cv2.destroyAllWindows()

    print("SMART E-WASTE BIN STOPPED")
