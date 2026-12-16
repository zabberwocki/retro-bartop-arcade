#!/bin/bash -e

install -m 755 files/arcade-sync-esde-input.py "${ROOTFS_DIR}/usr/local/bin/arcade-sync-esde-input.py"
install -m 755 files/arcade-drive-prompt.py "${ROOTFS_DIR}/usr/local/bin/arcade-drive-prompt.py"
install -m 755 files/arcade-start-kiosk.sh "${ROOTFS_DIR}/usr/local/bin/arcade-start-kiosk.sh"
install -m 755 files/arcade-kiosk-inner.sh "${ROOTFS_DIR}/usr/local/bin/arcade-kiosk-inner.sh"
install -d "${ROOTFS_DIR}/etc/systemd/system/getty@tty1.service.d"
install -m 644 files/tty1-autologin.conf "${ROOTFS_DIR}/etc/systemd/system/getty@tty1.service.d/autologin.conf"
install -m 644 files/bash_profile "${ROOTFS_DIR}/home/arcade/.bash_profile"

install -d "${ROOTFS_DIR}/home/arcade/.config/labwc"
install -m 644 files/labwc-rc.xml "${ROOTFS_DIR}/home/arcade/.config/labwc/rc.xml"

install -d "${ROOTFS_DIR}/home/arcade/ES-DE/settings"
install -d "${ROOTFS_DIR}/home/arcade/ES-DE/custom_systems"
install -d "${ROOTFS_DIR}/home/arcade/ES-DE/themes"
install -m 644 files/es_settings.xml "${ROOTFS_DIR}/home/arcade/ES-DE/settings/es_settings.xml"
install -m 644 files/es_systems.xml "${ROOTFS_DIR}/home/arcade/ES-DE/custom_systems/es_systems.xml"

on_chroot << 'EOF'
set -e

TMP_DL=$(mktemp -d)
trap 'rm -rf "$TMP_DL"' EXIT

# Clean up any previous AppImage install and build ES-DE v3.5.0 natively on Bookworm ARM64
if [ -x /usr/local/bin/es-de ] \
    && /usr/local/bin/es-de --version 2>/dev/null | grep -q '3\.5\.0' \
    && ! ldd /usr/local/bin/es-de 2>&1 | grep -q "not found" \
    && [ -x /usr/local/bin/es-pdf-convert ] \
    && [ -d /usr/local/share/es-de/resources ]; then
    echo "ES-DE v3.5.0 already built and verified for Bookworm ARM64; skipping recompile."
    rm -rf /opt/es-de
else
    rm -rf /opt/es-de /usr/local/bin/es-de

    BUILD_PKGS=(
        build-essential cmake gettext pkg-config
        libharfbuzz-dev libicu-dev libsdl2-dev
        libavcodec-dev libavfilter-dev libavformat-dev libavutil-dev
        libfreeimage-dev libfreetype6-dev libgit2-dev libcurl4-openssl-dev
        libpugixml-dev libasound2-dev libbluetooth-dev
        libgles2-mesa-dev libpoppler-cpp-dev
    )
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${BUILD_PKGS[@]}"

    echo "Building ES-DE v3.5.0 natively for Bookworm ARM64 (GLES 3.0)..."
    git clone --branch v3.5.0 --depth 1 https://gitlab.com/es-de/emulationstation-de.git "${TMP_DL}/es-de"
    cd "${TMP_DL}/es-de"
    cmake -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr/local -DGLES=on -DAPPLICATION_UPDATER=off .
    make -j"$(nproc)"
    make install
    cd /

    apt-mark manual \
        libharfbuzz0b libicu72 libfreeimage3 libfreetype6 libgit2-1.5 \
        libcurl4 libpugixml1v5 libasound2 libbluetooth3 libpoppler-cpp0v5 \
        libsdl2-2.0-0 libgles2 libavcodec59 libavfilter8 libavformat59 libavutil57
    DEBIAN_FRONTEND=noninteractive apt-get purge -y "${BUILD_PKGS[@]}"
    DEBIAN_FRONTEND=noninteractive apt-get autoremove -y
    apt-get clean
fi

test -x /usr/local/bin/es-de
test -x /usr/local/bin/es-pdf-convert
test -d /usr/local/share/es-de/resources
if ldd /usr/local/bin/es-de 2>&1 | grep -q "not found"; then
    echo "ERROR: Missing shared library or symbol version for /usr/local/bin/es-de" >&2
    ldd /usr/local/bin/es-de 2>&1 >&2 || true
    exit 1
fi
if ldd /usr/local/bin/es-pdf-convert 2>&1 | grep -q "not found"; then
    echo "ERROR: Missing shared library or symbol version for /usr/local/bin/es-pdf-convert" >&2
    ldd /usr/local/bin/es-pdf-convert 2>&1 >&2 || true
    exit 1
fi
/usr/local/bin/es-de --version

# Pre-install Art Book Next ES-DE theme (clean horizontal left-to-right system carousel, 4:3 + 16:9 adaptive)
echo "Installing Art Book Next ES-DE horizontal carousel theme..."
rm -rf /home/arcade/ES-DE/themes/art-book-next-es-de
if ! git clone --depth 1 https://github.com/anthonycaccese/art-book-next-es-de.git \
    /home/arcade/ES-DE/themes/art-book-next-es-de; then
    echo "WARN: theme clone failed, using bundled linear-es-de"
    sed -i 's/value="art-book-next-es-de"/value="linear-es-de"/' /home/arcade/ES-DE/settings/es_settings.xml
fi

# Link ES-DE gamelists directory to external drive (/mnt/arcade_roms/gamelists) so metadata persists across OS flashes
rm -rf /home/arcade/ES-DE/gamelists
ln -s /mnt/arcade_roms/gamelists /home/arcade/ES-DE/gamelists

# Pre-seed initial es_input.xml for DragonRise 0079:0006 encoders
/usr/local/bin/arcade-sync-esde-input.py || true

# Make labwc hide the pointer cursor globally via invisible xcursor / environment
cat > /home/arcade/.config/labwc/environment << 'ENVEOF'
WLR_NO_HARDWARE_CURSORS=1
XCURSOR_SIZE=1
ENVEOF

chown -R arcade:arcade /home/arcade
systemctl disable arcade-kiosk.service 2>/dev/null || true
rm -f /etc/systemd/system/arcade-kiosk.service
systemctl unmask getty@tty1.service || true
systemctl enable getty@tty1.service || true
EOF
