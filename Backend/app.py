
from flask import Flask, render_template, Response, jsonify
from teachable_machine import TeachableMachine
from pathlib import Path
import cv2
import threading
import time
import serial

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "AI_Model" / "keras_model.h5"
LABELS_PATH = BASE_DIR / "AI_Model" / "labels.txt"
IMAGE_PATH = BASE_DIR / "Backend" / "current_frame.jpg"

app = Flask(
    __name__,
    template_folder="../Dashboard/templates",
    static_folder="../Dashboard/static"
)

# The dashboard is hosted separately on Vercel. Restrict this to the deployed
# frontend origin once the Vercel URL is known.
@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response

print("Loading AI model...")
model = TeachableMachine(
    model_path=str(MODEL_PATH),
    labels_file_path=str(LABELS_PATH)
)
print("AI MODEL LOADED!")

data_lock = threading.Lock()
serial_lock = threading.Lock()

dashboard_data = {
    "prediction": "WAITING FOR OBJECT",
    "confidence": 0,
    "bin_status": "CLOSED",
    "esp32_status": "DISCONNECTED",
    "mode": "AUTO"
}

latest_jpeg = None
esp32 = None

# AUTOMATIC CONTROL SETTINGS
OPEN_DURATION = 5
REQUIRED_E_WASTE_DETECTIONS = 2
REQUIRED_CLEAR_DETECTIONS = 3

e_waste_count = 0
clear_count = 0
armed = True
open_until = 0


def connect_esp32():
    global esp32

    try:
        esp32 = serial.Serial("COM5", 115200, timeout=1)
        time.sleep(2)

        with data_lock:
            dashboard_data["esp32_status"] = "CONNECTED"

        print("ESP32 CONNECTED!")

    except Exception as error:
        esp32 = None

        with data_lock:
            dashboard_data["esp32_status"] = "DISCONNECTED"

        print("ESP32 ERROR:", error)


def send_command(command):
    global esp32

    if esp32 is None or not esp32.is_open:
        return False

    try:
        with serial_lock:
            esp32.write((command + "\n").encode())
            esp32.flush()

        with data_lock:
            dashboard_data["bin_status"] = (
                "OPEN" if command == "OPEN" else "CLOSED"
            )

        print("ESP32 COMMAND:", command)
        return True

    except Exception as error:
        print("SERIAL ERROR:", error)

        with data_lock:
            dashboard_data["esp32_status"] = "DISCONNECTED"

        return False


def automatic_control(prediction):
    global e_waste_count, clear_count
    global armed, open_until

    with data_lock:
        mode = dashboard_data["mode"]
        bin_status = dashboard_data["bin_status"]

    if mode != "AUTO":
        return

    now = time.time()

    # Close the bin after five seconds
    if bin_status == "OPEN" and now >= open_until:
        send_command("CLOSE")
        print("AUTOMATIC CLOSING COMPLETED")

    # Count consecutive E-waste detections
    if prediction == "E-WASTE DETECTED":
        e_waste_count += 1
        clear_count = 0

    else:
        e_waste_count = 0
        clear_count += 1

    # Open once for the detected object
    if (
        armed
        and e_waste_count >= REQUIRED_E_WASTE_DETECTIONS
        and bin_status == "CLOSED"
    ):
        if send_command("OPEN"):
            open_until = time.time() + OPEN_DURATION
            armed = False
            print("E-WASTE CONFIRMED: BIN OPEN FOR 5 SECONDS")

    # Rearm only after the object is removed
    if not armed and clear_count >= REQUIRED_CLEAR_DETECTIONS:
        armed = True
        print("SYSTEM REARMED FOR NEXT OBJECT")


def camera_worker():
    global latest_jpeg

    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not camera.isOpened():
        print("WEBCAM NOT DETECTED!")
        return

    print("WEBCAM CONNECTED!")

    frame_count = 0

    try:
        while True:
            success, frame = camera.read()

            if not success:
                time.sleep(0.1)
                continue

            frame_count += 1

            if frame_count % 5 == 0:
                cv2.imwrite(str(IMAGE_PATH), frame)

                result = model.classify_image(str(IMAGE_PATH))
                index = int(result["class_index"])
                confidence = float(result["class_confidence"])

                if confidence < 0.80:
                    prediction = "UNKNOWN OBJECT"
                elif index == 0:
                    prediction = "E-WASTE DETECTED"
                else:
                    prediction = "NON E-WASTE"

                with data_lock:
                    dashboard_data["prediction"] = prediction
                    dashboard_data["confidence"] = round(
                        confidence * 100, 1
                    )

                automatic_control(prediction)

            with data_lock:
                prediction = dashboard_data["prediction"]
                confidence = dashboard_data["confidence"]
                bin_status = dashboard_data["bin_status"]

            cv2.putText(
                frame, prediction, (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2
            )

            cv2.putText(
                frame, "Confidence: {}%".format(confidence), (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2
            )

            cv2.putText(
                frame, "BIN: " + bin_status, (20, 120),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2
            )

            encoded, buffer = cv2.imencode(".jpg", frame)

            if encoded:
                with data_lock:
                    latest_jpeg = buffer.tobytes()

    finally:
        camera.release()


def generate_frames():
    while True:
        with data_lock:
            frame = latest_jpeg

        if frame is not None:
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + frame + b"\r\n"
            )

        time.sleep(0.03)


@app.route("/")
def dashboard():
    return render_template("index.html")


@app.route("/video_feed")
def video_feed():
    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/status")
def status():
    with data_lock:
        return jsonify(dashboard_data.copy())


@app.route("/api/open", methods=["POST"])
def open_bin():
    with data_lock:
        if dashboard_data["mode"] != "MANUAL":
            return jsonify({
                "success": False,
                "message": "Switch to MANUAL mode first."
            })

    success = send_command("OPEN")

    return jsonify({
        "success": success,
        "message": "Bin opened" if success else "ESP32 connection failed"
    })


@app.route("/api/close", methods=["POST"])
def close_bin():
    with data_lock:
        if dashboard_data["mode"] != "MANUAL":
            return jsonify({
                "success": False,
                "message": "Switch to MANUAL mode first."
            })

    success = send_command("CLOSE")

    return jsonify({
        "success": success,
        "message": "Bin closed" if success else "ESP32 connection failed"
    })


@app.route("/api/mode", methods=["POST"])
def change_mode():
    global e_waste_count, clear_count, armed, open_until

    from flask import request

    mode = request.json.get("mode", "").upper()

    if mode not in ["AUTO", "MANUAL"]:
        return jsonify({"success": False, "message": "Invalid mode"})

    with data_lock:
        dashboard_data["mode"] = mode

    e_waste_count = 0
    clear_count = 0
    armed = True
    open_until = 0

    if mode == "MANUAL":
        send_command("CLOSE")

    return jsonify({
        "success": True,
        "message": "Operating mode changed to " + mode
    })


if __name__ == "__main__":
    print("SMART E-WASTE DASHBOARD STARTING")

    connect_esp32()

    worker = threading.Thread(target=camera_worker, daemon=True)
    worker.start()

    try:
        app.run(
            host="0.0.0.0",
            port=5000,
            debug=False,
            threaded=True,
            use_reloader=False
        )
    finally:
        if esp32 is not None and esp32.is_open:
            esp32.close()
