#!/usr/bin/env bash
# Run with sudo on the Ubuntu Raspberry Pi. Does not reboot or alter wiring.
set -euo pipefail
if [[ $EUID -ne 0 ]]; then
    echo "Run: sudo bash setup_oled.sh" >&2
    exit 1
fi
login_user="${SUDO_USER:-nkono}"
if ! grep -Eq '^dtparam=([^#]*,)?i2c_arm=on(,|[[:space:]]|$)' /boot/firmware/config.txt; then
    echo "HUMAN ACTION: enable dtparam=i2c_arm=on in /boot/firmware/config.txt, then reboot." >&2
    exit 1
fi
apt-get update
apt-get install -y i2c-tools python3-venv python3-pip python3-pil python3-lgpio
modprobe i2c-dev
printf 'i2c-dev\n' > /etc/modules-load.d/i2c-dev.conf
groupadd -f i2c
usermod -aG i2c "$login_user"
printf 'KERNEL=="i2c-[0-9]*", GROUP="i2c", MODE="0660"\n' > /etc/udev/rules.d/99-oled-i2c.rules
udevadm control --reload-rules
udevadm trigger --subsystem-match=i2c-dev
echo "Setup completed. Log out and back in to apply group membership."
if [[ ! -e /dev/i2c-1 ]]; then
    echo "HUMAN ACTION: save your work and reboot, then check i2cdetect -l."
fi
