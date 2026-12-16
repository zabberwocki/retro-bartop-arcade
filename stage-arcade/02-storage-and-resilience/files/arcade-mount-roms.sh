#!/bin/bash
set -u

MOUNT_POINT="/mnt/arcade_roms"
BOOT_CONF="/boot/firmware/arcade.conf"
[ -f "$BOOT_CONF" ] || BOOT_CONF="/boot/arcade.conf"

ROMS_DRIVE_LABEL="ARCADE_ROMS"
ROMS_WAIT_SECONDS=10

if [ -f "$BOOT_CONF" ]; then
    eval "$(tr -d '\r' < "$BOOT_CONF" | grep -E '^(ROMS_DRIVE_LABEL|ROMS_WAIT_SECONDS)=')"
fi

ARCADE_UID=$(id -u arcade 2>/dev/null || echo 1000)
ARCADE_GID=$(id -g arcade 2>/dev/null || echo 1000)

mkdir -p "$MOUNT_POINT"

ensure_arcade_skeleton() {
    local mp="$1"
    for sys in dos gbc gba nes n64 nds psx genesis snes arcade fbneo mame; do
        mkdir -p "${mp}/roms/${sys}"
    done
    mkdir -p \
        "${mp}/bios" \
        "${mp}/saves" \
        "${mp}/states" \
        "${mp}/gamelists" \
        "${mp}/downloaded_media"

    if [ ! -f "${mp}/bios/README-BIOS.txt" ]; then
        cat > "${mp}/bios/README-BIOS.txt" << 'BIOSDOC'
Place console BIOS files directly in this /bios directory on ARCADE_ROMS:

1. PlayStation 1 (SwanStation / PCSX-ReARMed):
   - scph5500.bin (JP)
   - scph5501.bin (US - required for most NTSC-U games)
   - scph5502.bin (EU)

2. Nintendo DS (melonDS DS):
   - bios7.bin
   - bios9.bin
   - firmware.bin

3. Sega CD / Mega-CD (optional, Genesis Plus GX):
   - bios_CD_U.bin, bios_CD_E.bin, bios_CD_J.bin

4. Game Boy Advance / Game Boy Color (optional, boot logos):
   - gba_bios.bin
   - gbc_bios.bin
BIOSDOC
    fi

    local fstype
    fstype=$(findmnt -n -o FSTYPE "$mp" 2>/dev/null || true)
    if [ "$fstype" = "ext4" ] || [ "$fstype" = "ext3" ]; then
        chown -R "${ARCADE_UID}:${ARCADE_GID}" \
            "${mp}/bios" "${mp}/saves" "${mp}/states" "${mp}/gamelists" "${mp}/downloaded_media" 2>/dev/null || true
        chown "${ARCADE_UID}:${ARCADE_GID}" "${mp}" "${mp}/roms" "${mp}/roms/"* 2>/dev/null || true
    fi
}

mount_device() {
    local dev="$1"
    if mountpoint -q "$MOUNT_POINT"; then
        ensure_arcade_skeleton "$MOUNT_POINT"
        return 0
    fi

    local fstype
    fstype=$(blkid -o value -s TYPE "$dev" 2>/dev/null || echo "auto")
    echo "arcade-mount-roms: Detected ${dev} with filesystem '${fstype}'"

    case "$fstype" in
        ext4|ext3|ext2)
            mount -t "$fstype" -o rw,noatime,nofail "$dev" "$MOUNT_POINT"
            ;;
        exfat)
            mount -t exfat -o "rw,noatime,uid=${ARCADE_UID},gid=${ARCADE_GID},umask=0002,iocharset=utf8" "$dev" "$MOUNT_POINT"
            ;;
        ntfs)
            if ! mount -t ntfs3 -o "rw,noatime,prealloc,uid=${ARCADE_UID},gid=${ARCADE_GID},umask=0002,iocharset=utf8" "$dev" "$MOUNT_POINT" 2>/dev/null; then
                echo "arcade-mount-roms: Cleaning NTFS dirty flag via ntfsfix on ${dev}..."
                ntfsfix -d "$dev" >/dev/null 2>&1 || true
                mount -t ntfs3 -o "rw,force,noatime,prealloc,uid=${ARCADE_UID},gid=${ARCADE_GID},umask=0002,iocharset=utf8" "$dev" "$MOUNT_POINT" \
                    || mount -t ntfs-3g -o "rw,noatime,uid=${ARCADE_UID},gid=${ARCADE_GID},umask=0002" "$dev" "$MOUNT_POINT"
            fi
            ;;
        vfat|fat32)
            mount -t vfat -o "rw,noatime,uid=${ARCADE_UID},gid=${ARCADE_GID},umask=0002,utf8" "$dev" "$MOUNT_POINT"
            ;;
        *)
            mount -o rw,noatime "$dev" "$MOUNT_POINT"
            ;;
    esac

    if mountpoint -q "$MOUNT_POINT"; then
        ensure_arcade_skeleton "$MOUNT_POINT"
        echo "arcade-mount-roms: Mounted ${dev} at ${MOUNT_POINT}"
        return 0
    fi
    return 1
}

find_labeled_device() {
    local by_label="/dev/disk/by-label/${ROMS_DRIVE_LABEL}"
    if [ -b "$by_label" ]; then
        readlink -f "$by_label"
        return 0
    fi
    local blk
    blk=$(blkid -L "$ROMS_DRIVE_LABEL" 2>/dev/null || true)
    if [ -n "$blk" ] && [ -b "$blk" ]; then
        echo "$blk"
        return 0
    fi
    return 1
}

MODE="${1:---boot}"

case "$MODE" in
    --unmount)
        if mountpoint -q "$MOUNT_POINT"; then
            umount -l "$MOUNT_POINT" || true
        fi
        exit 0
        ;;
    --dev)
        DEV="/dev/${2:-}"
        if [ -b "$DEV" ]; then
            mount_device "$DEV"
        fi
        exit 0
        ;;
    --dev-scan)
        if DEV=$(find_labeled_device); then
            mount_device "$DEV"
        fi
        exit 0
        ;;
    --boot|*)
        if mountpoint -q "$MOUNT_POINT"; then
            ensure_arcade_skeleton "$MOUNT_POINT"
            exit 0
        fi
        STEPS=$(( ROMS_WAIT_SECONDS * 2 ))
        for (( i=0; i<=STEPS; i++ )); do
            if DEV=$(find_labeled_device); then
                if mount_device "$DEV"; then
                    exit 0
                fi
            fi
            [ "$i" -lt "$STEPS" ] && sleep 0.5
        done
        echo "arcade-mount-roms: No USB drive labeled '${ROMS_DRIVE_LABEL}' detected after ${ROMS_WAIT_SECONDS}s (continuing to friendly cabinet prompt)."
        exit 0
        ;;
esac
