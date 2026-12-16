#!/bin/bash -e

install -m 644 files/99-arcade-controllers.rules "${ROOTFS_DIR}/etc/udev/rules.d/99-arcade-controllers.rules"
install -m 755 files/arcade-map-controllers "${ROOTFS_DIR}/usr/local/bin/arcade-map-controllers"
install -m 755 files/arcade-audio "${ROOTFS_DIR}/usr/local/bin/arcade-audio"
install -m 644 files/arcade-audio-init.service "${ROOTFS_DIR}/etc/systemd/system/arcade-audio-init.service"

on_chroot << 'EOF'
set -e
# Point /etc/asound.conf to /run/arcade/asound.conf so dynamic USB/HDMI switching works even with OverlayFS enabled
ln -sf /run/arcade/asound.conf /etc/asound.conf
systemctl enable arcade-audio-init.service
EOF
