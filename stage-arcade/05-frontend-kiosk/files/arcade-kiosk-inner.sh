#!/bin/bash
set -u

mkdir -p /var/log/arcade 2>/dev/null || true
exec >> /var/log/arcade/kiosk.log 2>&1

# Runs inside the minimal labwc Wayland kiosk session as user 'arcade'
export SDL_VIDEODRIVER="wayland,x11"
export XDG_CURRENT_DESKTOP=wlroots

# Ensure PipeWire/WirePlumber user audio daemons are active and apply USB/HDMI audio sink choice
systemctl --user start pipewire.service pipewire-pulse.service wireplumber.service 2>/dev/null || true
sleep 0.3
/usr/local/bin/arcade-audio apply 2>/dev/null || true

# Apply optional live display mode override via wlr-randr if configured in /boot/firmware/arcade.conf
if [ -f /run/arcade/env ]; then
    # shellcheck disable=SC1091
    source /run/arcade/env
    if [ -n "${DISPLAY_MODE:-}" ] && [ "${DISPLAY_MODE,,}" != "auto" ]; then
        OUT_NAME=$(wlr-randr 2>/dev/null | awk '/^[A-Z]/ {print $1; exit}')
        [ -n "$OUT_NAME" ] && wlr-randr --output "$OUT_NAME" --mode "${DISPLAY_MODE}Hz" 2>/dev/null \
            || wlr-randr --output "${OUT_NAME:-HDMI-A-1}" --custom-mode "${DISPLAY_MODE}Hz" 2>/dev/null || true
    fi
fi

# Appliance loop: wait cleanly if external drive is unplugged, then launch ES-DE carousel
while true; do
    if ! mountpoint -q /mnt/arcade_roms; then
        sudo /usr/local/bin/arcade-mount-roms.sh --dev-scan 2>/dev/null || true
    fi

    if ! mountpoint -q /mnt/arcade_roms; then
        /usr/local/bin/arcade-drive-prompt.py || sleep 2
    fi

    if mountpoint -q /mnt/arcade_roms; then
        /usr/local/bin/arcade-map-controllers 2>/dev/null || true
        /usr/local/bin/arcade-sync-esde-input.py 2>/dev/null || true

        if [ -f /run/arcade/sdl_gamecontrollerconfig ]; then
            SDL_GAMECONTROLLERCONFIG="$(cat /run/arcade/sdl_gamecontrollerconfig)"
            export SDL_GAMECONTROLLERCONFIG
        fi

        /usr/local/bin/es-de --no-splash || true
        sleep 1
    fi
done
