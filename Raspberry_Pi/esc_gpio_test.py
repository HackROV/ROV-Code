#!/usr/bin/env python3
"""Spin one ESC straight off a Pi GPIO pin (no PCA9685). PROPS OFF.

    python3 esc_gpio_test.py              # GPIO 5, 1600 us, 20 s
    python3 esc_gpio_test.py 6 1650 10    # GPIO 6, 1650 us, 10 s

Holds 1500 us (neutral) for 6 s so the ESC arms (4th argument changes it), spins, then back to neutral and off.
Pulses are capped to 1100-1900 us. Ctrl+C stops it safely.
"""
import sys, time
import lgpio

gpio = int(sys.argv[1]) if len(sys.argv) > 1 else 5
us = int(sys.argv[2]) if len(sys.argv) > 2 else 1600
secs = float(sys.argv[3]) if len(sys.argv) > 3 else 20
arm = float(sys.argv[4]) if len(sys.argv) > 4 else 6
us = max(1100, min(1900, us))

h = lgpio.gpiochip_open(0)
lgpio.gpio_claim_output(h, gpio, 0)
try:
    print(f"GPIO {gpio}: neutral 1500 us for {arm:g} s (ESC arms)")
    lgpio.tx_servo(h, gpio, 1500, 50)
    time.sleep(arm)
    print(f"GPIO {gpio}: {us} us for {secs:g} s")
    lgpio.tx_servo(h, gpio, us, 50)
    time.sleep(secs)
except KeyboardInterrupt:
    pass
finally:
    lgpio.tx_servo(h, gpio, 1500, 50)
    time.sleep(0.5)
    lgpio.tx_servo(h, gpio, 0)     # stop pulses
    lgpio.gpio_write(h, gpio, 0)
    lgpio.gpiochip_close(h)
    print("stopped")
