#!/bin/bash -e

on_chroot << 'EOF'
set -e

# Ensure arcade user belongs to all hardware, seat, audio, and input groups
for grp in video render input audio plugdev seat _seat netdev sudo adm dialout; do
    if getent group "$grp" >/dev/null 2>&1; then
        usermod -aG "$grp" arcade
    fi
done

# Passwordless sudo for arcade admin user over SSH
echo "arcade ALL=(ALL) NOPASSWD: ALL" > /etc/sudoers.d/010_arcade-nopasswd
chmod 0440 /etc/sudoers.d/010_arcade-nopasswd

# Disable swap to eliminate SD card wear
if systemctl list-unit-files | grep -q '^dphys-swapfile.service'; then
    systemctl disable dphys-swapfile.service || true
    systemctl mask dphys-swapfile.service || true
fi
rm -f /var/swap

# Configure RAM-backed tmpfs mounts for zero idle SD card writes
grep -q ' /tmp tmpfs ' /etc/fstab || cat >> /etc/fstab << 'FSTAB'
tmpfs /tmp tmpfs defaults,noatime,nosuid,nodev,size=256M 0 0
tmpfs /var/tmp tmpfs defaults,noatime,nosuid,nodev,size=128M 0 0
tmpfs /var/log tmpfs defaults,noatime,nosuid,nodev,mode=0755,size=64M 0 0
FSTAB

# Ensure required /var/log subdirectories exist in tmpfs at boot
cat > /etc/tmpfiles.d/arcade-varlog.conf << 'TMPFILES'
d /var/log/apt 0755 root root -
d /var/log/journal 0755 root systemd-journal -
d /var/log/private 0700 root root -
d /var/log/arcade 0755 arcade arcade -
TMPFILES

# Keep systemd journal strictly in RAM
mkdir -p /etc/systemd/journald.conf.d
cat > /etc/systemd/journald.conf.d/arcade-volatile.conf << 'JOURNAL'
[Journal]
Storage=volatile
RuntimeMaxUse=32M
ForwardToConsole=no
ForwardToWall=no
JOURNAL

# Tune ext4 root mount options in /etc/fstab for power-cut resilience (noatime,commit=60)
# Ensure ext4-only commit=60 is NEVER applied to tmpfs/vfat, and apply it idempotently ONLY to ext4
sed -i '/[[:space:]]ext4[[:space:]]/! s/,commit=60//g' /etc/fstab
sed -i '/[[:space:]]ext4[[:space:]]/{/commit=/! s/\bdefaults,noatime\b/defaults,noatime,commit=60/}' /etc/fstab

# Disable background timers & wait-online blockers for instant offline cabinet boot
for svc in \
    apt-daily.timer \
    apt-daily-upgrade.timer \
    apt-daily.service \
    apt-daily-upgrade.service \
    man-db.timer \
    e2scrub_all.timer \
    ModemManager.service \
    NetworkManager-wait-online.service \
    systemd-networkd-wait-online.service; do
    systemctl disable "$svc" 2>/dev/null || true
    systemctl mask "$svc" 2>/dev/null || true
done

# Enable essential cabinet services
systemctl enable NetworkManager.service
systemctl enable avahi-daemon.service
systemctl enable ssh.service
systemctl enable getty@tty2.service || true

# Suppress MOTD / login banners on TTYs
touch /home/arcade/.hushlogin
chown arcade:arcade /home/arcade/.hushlogin
rm -f /etc/issue /etc/issue.net
touch /etc/issue /etc/issue.net
EOF
