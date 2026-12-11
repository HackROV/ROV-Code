# Run on the Pi


import pigpio
import socket
import time

pi = pigpio.pi()
if not pi.connected:
    print("Failed to connect to pigpio daemon.")
    exit()

motor_pins = [5, 6, 13, 19, 26, 21]  # FL, FR, RL, RR, V1, V2

all_pins = motor_pins

for pin in all_pins:
    pi.set_mode(pin, pigpio.OUTPUT)
    pi.set_servo_pulsewidth(pin, 1500)

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", 5005))
sock.settimeout(0.1)

print("Listening for commands on port 5005...")

try:
    while True:
        try:
            data, addr = sock.recvfrom(1024)
            values = list(map(int, data.decode().strip().split(",")))

            if len(values) == 6:
                motor_pwms = values[:6]

                for i, pin in enumerate(motor_pins):
                    pi.set_servo_pulsewidth(pin, motor_pwms[i])

                print(f"Motors: {motor_pwms}")

        except socket.timeout:
            pass

except KeyboardInterrupt:
    print("Stopping...")

finally:
    for pin in all_pins:
        pi.set_servo_pulsewidth(pin, 1500)
        time.sleep(0.1)
        pi.set_servo_pulsewidth(pin, 0)
    pi.stop()
    sock.close()

