#!/bin/bash
set -u

BOOT_DIR="/boot/firmware"
[ -d "$BOOT_DIR" ] || BOOT_DIR="/boot"

CONF_FILE="${BOOT_DIR}/arcade.conf"
BOOT_CONFIG_TXT="${BOOT_DIR}/config.txt"
CMDLINE_TXT="${BOOT_DIR}/cmdline.txt"

mkdir -p /run/arcade /var/log/arcade
chmod 0755 /run/arcade /var/log/arcade
exec >> /var/log/arcade/boot-config.log 2>&1

AUDIO_OUTPUT="auto"
AUDIO_VOLUME="85"
DISPLAY_MODE="auto"
RETROARCH_ASPECT="core"
SWAP_PLAYERS="0"
INVERT_JOYSTICKS="0"
FRONTEND_MODE="kiosk"
ROMS_DRIVE_LABEL="ARCADE_ROMS"
ROMS_WAIT_SECONDS="10"
WIFI_COUNTRY="US"
WIFI_SSID=""
WIFI_PASSWORD=""
SSH_AUTHORIZED_KEY=""

# Parse arcade.conf safely via Python so passwords with '$', '!', or spaces never expand
if [ -f "$CONF_FILE" ]; then
    PARSED_CONF="/run/arcade/arcade.conf.parsed"
    python3 - "$CONF_FILE" "$PARSED_CONF" << 'PYCONF'
import shlex
import sys

ALLOWED = {
    "AUDIO_OUTPUT", "AUDIO_VOLUME", "DISPLAY_MODE", "RETROARCH_ASPECT",
    "SWAP_PLAYERS", "INVERT_JOYSTICKS", "FRONTEND_MODE", "ROMS_DRIVE_LABEL", "ROMS_WAIT_SECONDS",
    "WIFI_COUNTRY", "WIFI_SSID", "WIFI_PASSWORD", "SSH_AUTHORIZED_KEY",
}

src, dst = sys.argv[1], sys.argv[2]
out_lines = []
with open(src, "r", encoding="utf-8-sig", errors="ignore") as f:
    for raw in f:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if key not in ALLOWED:
            continue
        val = val.strip()
        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            val = val[1:-1]
        out_lines.append(f"{key}={shlex.quote(val)}")

with open(dst, "w", encoding="utf-8") as f:
    f.write("\n".join(out_lines) + "\n")
PYCONF
    # shellcheck disable=SC1090
    source "$PARSED_CONF"
fi

# Check if user uncommented an arcade_video_mode= preset in config.txt
if [ -f "$BOOT_CONFIG_TXT" ]; then
    CFG_MODE=$(tr -d '\r' < "$BOOT_CONFIG_TXT" | grep -E '^[[:space:]]*arcade_video_mode=' | tail -n1 | cut -d= -f2- | tr -d '[:space:]"')
    if [ -n "$CFG_MODE" ]; then
        DISPLAY_MODE="$CFG_MODE"
    fi
fi

# Export normalized runtime config to /run/arcade/env (works even under OverlayFS read-only root)
cat > /run/arcade/env << EOF
AUDIO_OUTPUT="${AUDIO_OUTPUT}"
AUDIO_VOLUME="${AUDIO_VOLUME}"
DISPLAY_MODE="${DISPLAY_MODE}"
RETROARCH_ASPECT="${RETROARCH_ASPECT}"
SWAP_PLAYERS="${SWAP_PLAYERS}"
INVERT_JOYSTICKS="${INVERT_JOYSTICKS}"
FRONTEND_MODE="${FRONTEND_MODE}"
ROMS_DRIVE_LABEL="${ROMS_DRIVE_LABEL}"
ROMS_WAIT_SECONDS="${ROMS_WAIT_SECONDS}"
EOF

# Write RetroArch runtime video aspect include
ASPECT_INDEX="22" # 22 = Core Provided (clean 4:3 and 16:9 handling)
if [ "${RETROARCH_ASPECT,,}" = "full" ] || [ "${RETROARCH_ASPECT,,}" = "stretch" ]; then
    ASPECT_INDEX="1" # 16:9 / Fullscreen stretch
fi
cat > /run/arcade/video.cfg << EOF
aspect_ratio_index = "${ASPECT_INDEX}"
EOF
chown -R arcade:arcade /run/arcade

# Sync kernel KMS video=HDMI-A-1:... parameter in cmdline.txt if boot partition is writable
if [ -f "$CMDLINE_TXT" ] && [ -w "$CMDLINE_TXT" ]; then
    CUR_CMDLINE=$(tr -d '\n\r' < "$CMDLINE_TXT")
    STRIPPED_CMDLINE=$(echo "$CUR_CMDLINE" | sed -E 's/video=HDMI-A-1:[^ ]+//g' | sed -E 's/[[:space:]]+/ /g; s/[[:space:]]+$//')
    if [ "${DISPLAY_MODE,,}" = "auto" ] || [ -z "$DISPLAY_MODE" ]; then
        TARGET_CMDLINE="$STRIPPED_CMDLINE"
    else
        TARGET_CMDLINE="${STRIPPED_CMDLINE} video=HDMI-A-1:${DISPLAY_MODE}D"
    fi
    if [ "$CUR_CMDLINE" != "$TARGET_CMDLINE" ]; then
        echo "$TARGET_CMDLINE" > "$CMDLINE_TXT"
    fi
fi

# Provision SSH authorized key if provided in arcade.conf
if [ -n "$SSH_AUTHORIZED_KEY" ]; then
    SSH_DIR="/home/arcade/.ssh"
    AUTH_KEYS="${SSH_DIR}/authorized_keys"
    mkdir -p "$SSH_DIR"
    chmod 0700 "$SSH_DIR"
    touch "$AUTH_KEYS"
    grep -qF "$SSH_AUTHORIZED_KEY" "$AUTH_KEYS" || echo "$SSH_AUTHORIZED_KEY" >> "$AUTH_KEYS"
    chmod 0600 "$AUTH_KEYS"
    chown -R arcade:arcade "$SSH_DIR"
fi

# Provision Wi-Fi via Bookworm NetworkManager if WIFI_SSID is set in arcade.conf
if [ -n "$WIFI_SSID" ] && command -v nmcli >/dev/null 2>&1; then
    if [ -n "$WIFI_COUNTRY" ]; then
        raspi-config nonint do_wifi_country "$WIFI_COUNTRY" 2>/dev/null || true
        iw reg set "$WIFI_COUNTRY" 2>/dev/null || true
    fi
    rfkill unblock all 2>/dev/null || true
    nmcli radio wifi on 2>/dev/null || true

    # Wait up to 5s for wlan0 to appear after radio unblock
    for _ in $(seq 1 10); do
        if nmcli -t -f DEVICE device 2>/dev/null | grep -qx "wlan0"; then
            break
        fi
        sleep 0.5
    done

    # Detect WPA3-only SAE vs WPA2/mixed PSK if visible in scan cache
    WIFI_KEY_MGMT="wpa-psk"
    if [ -n "$WIFI_PASSWORD" ]; then
        SCAN_SEC=$(nmcli -t -f SSID,SECURITY dev wifi list --rescan yes 2>/dev/null | awk -F: -v s="$WIFI_SSID" '$1 == s {print $2; exit}')
        if echo "$SCAN_SEC" | grep -q "SAE" && ! echo "$SCAN_SEC" | grep -q "WPA2"; then
            WIFI_KEY_MGMT="sae"
        fi
    fi

    NM_CONN="/etc/NetworkManager/system-connections/arcade-wifi.nmconnection"
    mkdir -p /etc/NetworkManager/system-connections
    python3 - "$NM_CONN" "$WIFI_SSID" "$WIFI_PASSWORD" "$WIFI_KEY_MGMT" << 'PYWIFI'
import sys
import uuid

path, ssid, psk, key_mgmt = sys.argv[1:5]
conn_uuid = str(uuid.uuid4())
lines = [
    "[connection]",
    "id=arcade-wifi",
    f"uuid={conn_uuid}",
    "type=wifi",
    "interface-name=wlan0",
    "autoconnect=true",
    "autoconnect-priority=100",
    "",
    "[wifi]",
    "mode=infrastructure",
    f"ssid={ssid}",
]
if psk:
    lines += [
        "",
        "[wifi-security]",
        f"key-mgmt={key_mgmt}",
        f"psk={psk}",
    ]
lines += [
    "",
    "[ipv4]",
    "method=auto",
    "",
    "[ipv6]",
    "addr-gen-mode=default",
    "method=auto",
    "",
]
with open(path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
PYWIFI
    chown root:root "$NM_CONN"
    chmod 0600 "$NM_CONN"

    nmcli connection reload >/dev/null 2>&1 || true
    nmcli --wait 0 connection up "arcade-wifi" >/var/log/arcade/wifi.log 2>&1 || true
fi

# Sync ES-DE UIMode (Kiosk vs Full) if settings XML is writable
ES_SETTINGS="/home/arcade/ES-DE/settings/es_settings.xml"
if [ -f "$ES_SETTINGS" ] && [ -w "$ES_SETTINGS" ]; then
    UI_VAL="kiosk"
    [ "${FRONTEND_MODE,,}" = "full" ] && UI_VAL="full"
    sed -i -E "s|(<string name=\"UIMode\" value=\")[^\"]*(\"[[:space:]]*/>)|\1${UI_VAL}\2|" "$ES_SETTINGS" 2>/dev/null || true
fi
