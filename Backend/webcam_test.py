
import cv2

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():
    print("ERROR: Webcam not detected!")
else:
    print("WEBCAM CONNECTED SUCCESSFULLY!")

    while True:
        ret, frame = camera.read()

        if not ret:
            print("Unable to capture video")
            break

        cv2.imshow("SMART E-WASTE BIN - LIVE CAMERA", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

camera.release()
cv2.destroyAllWindows()
