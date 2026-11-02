# Run on the Pi
#sophiecheck

import pigpio
import socket
import time

pi = pigpio.pi()
if not pi.connected:
    print("Failed to connect to pigpio daemon.")
    exit()

motor_pins = [18, 19, 13, 12, 6, 5, 26, 16]
CLAW_PIN = 17
TURN_PIN = 27

all_pins = motor_pins + [CLAW_PIN, TURN_PIN]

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

            if len(values) == 10:
                motor_pwms = values[:8]

                # No restrictions on claw or turn
                claw_pwm = values[8]
                turn_pwm = values[9]

                for i, pin in enumerate(motor_pins):
                    pi.set_servo_pulsewidth(pin, motor_pwms[i])

                pi.set_servo_pulsewidth(CLAW_PIN, claw_pwm)
                pi.set_servo_pulsewidth(TURN_PIN, turn_pwm)

                print(f"Motors: {motor_pwms} | Claw: {claw_pwm} | Turn: {turn_pwm}")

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

