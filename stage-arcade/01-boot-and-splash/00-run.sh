#!/bin/bash -e

# Determine boot mount inside ROOTFS_DIR (/boot/firmware on Bookworm)
BOOT_PATH="${ROOTFS_DIR}/boot/firmware"
if [ ! -d "${BOOT_PATH}" ]; then
    BOOT_PATH="${ROOTFS_DIR}/boot"
fi

install -m 644 files/config.txt "${BOOT_PATH}/config.txt"
install -m 644 files/arcade.conf "${BOOT_PATH}/arcade.conf"

# Rewrite cmdline.txt for completely silent appliance boot + HDMI-A-1 digital hotplug resilience
if [ -f "${BOOT_PATH}/cmdline.txt" ]; then
    ORIG_CMDLINE=$(tr -d '\n\r' < "${BOOT_PATH}/cmdline.txt")
    # Remove noisy serial console, tty1 console, and duplicate loglevel/splash flags
    CLEAN_CMDLINE=$(echo "${ORIG_CMDLINE}" \
        | sed -E 's/console=serial0,[0-9]+ ?//g' \
        | sed -E 's/console=ttyAMA[0-9]+,[0-9]+ ?//g' \
        | sed -E 's/console=tty1/console=tty3/g' \
        | sed -E 's/\b(quiet|splash|logo\.nologo)\b ?//g' \
        | sed -E 's/\bloglevel=[0-9]+ ?//g')
    echo "${CLEAN_CMDLINE} quiet splash loglevel=0 logo.nologo vt.global_cursor_default=0 plymouth.ignore-serial-consoles systemd.show_status=false rd.udev.log_level=0 cfg80211.ieee80211_regdom=US" > "${BOOT_PATH}/cmdline.txt"
fi

# Install Plymouth arcade theme and splash helpers
install -d "${ROOTFS_DIR}/usr/share/plymouth/themes/arcade"
install -m 644 files/arcade.plymouth "${ROOTFS_DIR}/usr/share/plymouth/themes/arcade/arcade.plymouth"
install -m 644 files/arcade.script "${ROOTFS_DIR}/usr/share/plymouth/themes/arcade/arcade.script"
install -m 755 files/generate-default-splash.py "${ROOTFS_DIR}/usr/local/bin/generate-default-splash.py"
install -m 755 files/arcade-splash.sh "${ROOTFS_DIR}/usr/local/bin/arcade-splash.sh"
install -m 644 files/arcade-splash.service "${ROOTFS_DIR}/etc/systemd/system/arcade-splash.service"

on_chroot << 'EOF'
set -e
BOOT_DIR="/boot/firmware"
[ -d "$BOOT_DIR" ] || BOOT_DIR="/boot"

/usr/local/bin/generate-default-splash.py "${BOOT_DIR}/splash.png"
cp -f "${BOOT_DIR}/splash.png" /usr/share/plymouth/themes/arcade/splash.png

plymouth-set-default-theme -R arcade || update-initramfs -u -k all
systemctl enable arcade-splash.service
EOF
