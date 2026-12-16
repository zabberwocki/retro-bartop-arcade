#!/bin/bash
set -e

BOOT_DIR="/boot/firmware"
[ -d "$BOOT_DIR" ] || BOOT_DIR="/boot"

THEME_PNG="/usr/share/plymouth/themes/arcade/splash.png"
BOOT_PNG="${BOOT_DIR}/splash.png"
BOOT_MP4="${BOOT_DIR}/splash.mp4"

# 1. Sync custom splash.png dropped onto the FAT32 boot partition
if [ -f "$BOOT_PNG" ] && [ -f "$THEME_PNG" ]; then
    if ! cmp -s "$BOOT_PNG" "$THEME_PNG"; then
        if [ -w "$THEME_PNG" ] && ! grep -q ' / overlay ' /proc/mounts; then
            cp -f "$BOOT_PNG" "$THEME_PNG"
            nohup update-initramfs -u -k all >/dev/null 2>&1 &
        fi
    fi
fi

# 2. If user placed a custom splash.mp4 on the boot partition, play it via KMS/DRM
if [ -f "$BOOT_MP4" ]; then
    plymouth quit || true
    mpv --vo=gpu --gpu-context=drm --hwdec=auto \
        --really-quiet --no-osc --no-osd-bar --no-input-default-bindings \
        --keepaspect=yes "$BOOT_MP4" || true
fi
