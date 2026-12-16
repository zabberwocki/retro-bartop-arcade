#!/bin/bash -e

install -m 644 files/99-arcade-roms.rules "${ROOTFS_DIR}/etc/udev/rules.d/99-arcade-roms.rules"
install -m 755 files/arcade-mount-roms.sh "${ROOTFS_DIR}/usr/local/bin/arcade-mount-roms.sh"
install -m 644 files/arcade-roms-mount.service "${ROOTFS_DIR}/etc/systemd/system/arcade-roms-mount.service"
install -m 644 files/arcade-roms-hotplug@.service "${ROOTFS_DIR}/etc/systemd/system/arcade-roms-hotplug@.service"
install -m 644 files/arcade-roms-unmount.service "${ROOTFS_DIR}/etc/systemd/system/arcade-roms-unmount.service"

install -m 755 files/arcade-boot-config.sh "${ROOTFS_DIR}/usr/local/bin/arcade-boot-config.sh"
install -m 644 files/arcade-boot-config.service "${ROOTFS_DIR}/etc/systemd/system/arcade-boot-config.service"
install -m 755 files/arcade-readonly "${ROOTFS_DIR}/usr/local/bin/arcade-readonly"

install -d "${ROOTFS_DIR}/mnt/arcade_roms"

on_chroot << 'EOF'
set -e
cat > /etc/tmpfiles.d/arcade-run.conf << 'TMPF'
d /run/arcade 0755 arcade arcade -
TMPF

systemctl enable arcade-boot-config.service
systemctl enable arcade-roms-mount.service
EOF
