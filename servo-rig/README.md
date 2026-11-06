# PCA9685 servo/ESC test rig (Raspberry Pi)

Wiring: PCA9685 on I2C (0x40), OE on GPIO 17 (safety stop), separate supply on V+.

Setup on the Pi (Pi OS / Debian):

    sudo apt install -y python3-venv python3-dev build-essential python3-gpiozero python3-lgpio i2c-tools
    python3 -m venv --system-site-packages ~/pwmtest
    ~/pwmtest/bin/pip install -r servo-rig/requirements.txt
    sudo ln -sf "$PWD/servo-rig/pca" /usr/local/bin/pca

Commands: `pca interactive|sweep|wave|scan|angle|center`, `pca calibrate`, `pca esc`,
`pca estop`, `pca release`, `pca scan-i2c`.
Per-servo calibration is saved to ~/.pca_calibration.json on the Pi (not in the repo).

Status: the multi-channel tester, calibrator (manual and current modes) and ESC mode
have not been run on hardware yet. Test with props off and one channel first.
