
import serial
import time

# Connect to ESP32
esp32 = serial.Serial("COM5", 115200, timeout=2)

time.sleep(2)

print("ESP32 CONNECTED SUCCESSFULLY")

while True:
    command = input("Enter OPEN or CLOSE (or EXIT): ").strip().upper()

    if command == "OPEN":
        esp32.write(b"OPEN\n")
        print("OPEN command sent")

    elif command == "CLOSE":
        esp32.write(b"CLOSE\n")
        print("CLOSE command sent")

    elif command == "EXIT":
        break

    else:
        print("Please enter OPEN, CLOSE or EXIT")

esp32.close()
print("ESP32 DISCONNECTED")
