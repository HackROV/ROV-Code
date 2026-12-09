#!/usr/bin/env python3
"""ROV receiver, direct-GPIO version (no PCA9685). Runs on the Pi.

Same as rov_pi_new.py, but each ESC signal wire goes straight to a Pi GPIO pin and
the 50 Hz pulses come from lgpio (already on Raspberry Pi OS). Works with the same
laptop script, rov_topside_new.py.

Packet: "FL,FR,RL,RR,V1,V2" as PWM duty cycle in percent of the 20 ms (50 Hz) period,
e.g. "7.500,7.500,7.500,7.500,8.000,8.000". 7.5% = 1500 us = neutral.
Duty is capped at 5.5-9.5% (1100-1900 us) no matter what arrives.
If no valid packet arrives for FAILSAFE_S, every thruster goes to neutral.

Claw servos are not handled yet.
RUN WITH PROPS REMOVED until every thruster's direction has been checked.
"""
import math, signal, socket, sys, time
import lgpio

# ------------------------------------------------------------------ config
# GPIO (BCM) number for each thruster. Physical header pin in the comment.
THRUSTERS = ["FL", "FR", "RL", "RR", "V1", "V2"]
PINS = {"FL": 5,    # pin 29
        "FR": 6,    # pin 31
        "RL": 13,   # pin 33
        "RR": 19,   # pin 35
        "V1": 26,   # pin 37
        "V2": 21}   # pin 40

PORT = 5005
NEUTRAL_PCT = 7.5         # 1500 us
LIMIT_PCT = (5.5, 9.5)    # 1100-1900 us, Blue Robotics Basic ESC range; nothing goes outside this
FAILSAFE_S = 0.3          # no packet for this long -> all thrusters neutral
ARM_S = 6                 # hold neutral this long at startup so the ESCs arm (3 s was too short)
LOOP_S = 0.02             # 50 Hz, same rate as the PWM itself
PRINT_S = 0.5             # status line every half second
# -------------------------------------------------------------------------

PWM_HZ = 50
PERIOD_US = 1_000_000 // PWM_HZ   # 20000 us


class Rig:
    """Servo-style pulses on Pi GPIO pins via lgpio."""

    def __init__(self):
        self.h = lgpio.gpiochip_open(0)
        for pin in PINS.values():
            lgpio.gpio_claim_output(self.h, pin, 0)
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))

    def set_us(self, pin, us):
        lgpio.tx_servo(self.h, pin, us, PWM_HZ)

    def shutdown(self):
        for pin in PINS.values():
            try:
                lgpio.tx_servo(self.h, pin, 0)   # stop pulses
                lgpio.gpio_write(self.h, pin, 0)
            except lgpio.error:
                pass
        lgpio.gpiochip_close(self.h)
        print("Pulses stopped, pins low.")


def parse(data):
    """'7.5,7.5,...' (6 duty-cycle %) -> list of %, or None if the packet is bad."""
    try:
        vals = [float(x) for x in data.decode().strip().split(",")]
    except (UnicodeDecodeError, ValueError):
        return None
    if len(vals) != len(THRUSTERS) or not all(math.isfinite(v) for v in vals):
        return None
    if not all(0 <= v <= 100 for v in vals):
        return None   # not percentages (e.g. an old script sending 1500 us): ignore, don't cap to full power
    return [max(LIMIT_PCT[0], min(LIMIT_PCT[1], v)) for v in vals]


def pct_to_us(pct):
    """Duty cycle % -> pulse width in us, capped to the ESC range."""
    pct = max(LIMIT_PCT[0], min(LIMIT_PCT[1], pct))
    return round(pct / 100 * PERIOD_US)


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", PORT))
    sock.setblocking(False)

    rig = Rig()
    cur = {n: NEUTRAL_PCT for n in THRUSTERS}
    written = {}

    def write():
        for n, pct in cur.items():
            us = pct_to_us(pct)
            if written.get(n) != us:         # only restart a pin's pulses when it changed
                rig.set_us(PINS[n], us)
                written[n] = us

    try:
        write()
        print(f"Holding neutral for {ARM_S} s so the ESCs arm...")
        time.sleep(ARM_S)
        while True:                          # throw away anything sent while arming
            try:
                sock.recvfrom(1024)
            except BlockingIOError:
                break
        print(f"Listening on UDP port {PORT}. Ctrl+C to stop.")

        last_rx = 0.0
        failsafe = True
        last_print = time.monotonic()

        while True:
            # Read everything waiting; keep only the newest valid packet.
            while True:
                try:
                    data, _ = sock.recvfrom(1024)
                except BlockingIOError:
                    break
                p = parse(data)
                if p:
                    cur = dict(zip(THRUSTERS, p))
                    last_rx = time.monotonic()

            now = time.monotonic()
            if now - last_rx > FAILSAFE_S:
                if not failsafe:
                    print("FAILSAFE: no packets from topside, thrusters to neutral")
                failsafe = True
                cur = {n: NEUTRAL_PCT for n in THRUSTERS}
            elif failsafe:
                print("Link OK")
                failsafe = False

            write()

            if now - last_print >= PRINT_S:
                last_print = now
                tag = "FAILSAFE" if failsafe else "ok"
                print(f"[{tag}] " + "  ".join(f"{n}:{cur[n]:.2f}%" for n in THRUSTERS))

            time.sleep(LOOP_S)

    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        try:
            cur = {n: NEUTRAL_PCT for n in THRUSTERS}
            written.clear()
            write()
            time.sleep(0.5)
        except Exception:
            pass
        rig.shutdown()
        sock.close()


if __name__ == "__main__":
    main()
