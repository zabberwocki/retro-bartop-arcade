#!/bin/bash
set -u
mkdir -p /var/log/arcade 2>/dev/null || true
LOG_FILE="/var/log/arcade/kiosk.log"
export XDG_SESSION_TYPE=wayland
export WLR_NO_HARDWARE_CURSORS=1
while true; do
    /usr/bin/labwc -C /home/arcade/.config/labwc -s /usr/local/bin/arcade-kiosk-inner.sh >> "$LOG_FILE" 2>&1 || true
    sleep 2
done
