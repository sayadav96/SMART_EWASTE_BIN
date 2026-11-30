import serial
import time

PORT = "COM5"
BAUD_RATE = 115200

try:
    esp32 = serial.Serial(PORT, BAUD_RATE, timeout=1)

    time.sleep(2)

    print("ESP32 CONNECTED SUCCESSFULLY!")

    esp32.write(b"OPEN\n")
    print("OPEN command sent")

    time.sleep(2)

    esp32.write(b"CLOSE\n")
    print("CLOSE command sent")

    esp32.close()

except Exception as error:
    print("ESP32 CONNECTION ERROR:", error)