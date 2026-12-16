#!/bin/bash -e

install -m 755 files/arcade-launch-game "${ROOTFS_DIR}/usr/local/bin/arcade-launch-game"

install -d "${ROOTFS_DIR}/home/arcade/.config/retroarch/autoconfig/udev"
install -d "${ROOTFS_DIR}/home/arcade/.config/retroarch/config"
install -m 644 files/retroarch.cfg "${ROOTFS_DIR}/home/arcade/.config/retroarch/retroarch.cfg"
install -m 644 "files/DragonRise_Inc.___Generic___USB__Joystick__.cfg" \
    "${ROOTFS_DIR}/home/arcade/.config/retroarch/autoconfig/udev/DragonRise_Inc.___Generic___USB__Joystick__.cfg"

cp -r files/overrides/* "${ROOTFS_DIR}/home/arcade/.config/retroarch/config/"

CFG_ROOT="${ROOTFS_DIR}/home/arcade/.config/retroarch/config"
find "${CFG_ROOT}" -maxdepth 2 -name '*.rmp' -print0 | while IFS= read -r -d '' rmp; do
    core_dir="$(basename "$(dirname "$rmp")")"
    install -d "${CFG_ROOT}/remaps/${core_dir}"
    mv "$rmp" "${CFG_ROOT}/remaps/${core_dir}/"
done

on_chroot << 'EOF'
set -e

CORE_DIR="/usr/lib/aarch64-linux-gnu/libretro"
INFO_DIR="/usr/share/libretro/info"
mkdir -p "$CORE_DIR" "$INFO_DIR"

BUILDBOT_BASE="https://buildbot.libretro.com/nightly/linux/aarch64/latest"

# All 9 target systems + alternates + classic arcade cores (verified on Libretro aarch64 buildbot)
CORES=(
    dosbox_pure
    gambatte
    mgba
    fceumm
    mupen64plus_next
    melondsds
    melonds
    swanstation
    pcsx_rearmed
    genesis_plus_gx
    snes9x
    fbneo
    mame2003_plus
)

TMP_DL=$(mktemp -d)
trap 'rm -rf "$TMP_DL"' EXIT

echo "Fetching Libretro core info database..."
curl -fsSL --retry 4 "https://buildbot.libretro.com/assets/frontend/info.zip" -o "${TMP_DL}/info.zip" \
    && unzip -oq "${TMP_DL}/info.zip" -d "$INFO_DIR" \
    || echo "WARN: core info download failed"

for core in "${CORES[@]}"; do
    echo "Fetching ARM64 Libretro core: ${core}_libretro.so..."
    curl -fsSL --retry 4 "${BUILDBOT_BASE}/${core}_libretro.so.zip" -o "${TMP_DL}/${core}.zip"
    unzip -oq "${TMP_DL}/${core}.zip" -d "$CORE_DIR"
    chmod 0644 "${CORE_DIR}/${core}_libretro.so"
done

# Optional alternate GBC core: install libretro-sameboy from Debian if available, else gearboy from buildbot
if apt-cache show libretro-sameboy >/dev/null 2>&1; then
    apt-get install -y --no-install-recommends libretro-sameboy || true
fi
if [ ! -f "${CORE_DIR}/sameboy_libretro.so" ]; then
    if curl -fsSL --retry 3 "${BUILDBOT_BASE}/gearboy_libretro.so.zip" -o "${TMP_DL}/gearboy.zip"; then
        unzip -oq "${TMP_DL}/gearboy.zip" -d "$CORE_DIR"
    fi
fi

# Duplicate melonDS DS remap under legacy melonDS folder name as well
if [ -f "/home/arcade/.config/retroarch/config/remaps/melonDS DS/melonDS DS.rmp" ]; then
    mkdir -p "/home/arcade/.config/retroarch/config/remaps/melonDS"
    cp -f "/home/arcade/.config/retroarch/config/remaps/melonDS DS/melonDS DS.rmp" \
        "/home/arcade/.config/retroarch/config/remaps/melonDS/melonDS.rmp" || true
fi

chown -R arcade:arcade /home/arcade/.config
EOF
