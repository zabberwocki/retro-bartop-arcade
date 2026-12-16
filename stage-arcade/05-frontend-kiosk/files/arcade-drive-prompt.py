#!/usr/bin/env python3
"""
Friendly fullscreen cabinet screen displayed when the external USB hard drive
labeled 'ARCADE_ROMS' is unplugged at boot. Automatically detects hotplug and
launches into ES-DE the instant the drive mounts at /mnt/arcade_roms.
"""
import os
import subprocess
import sys
import time
import pygame

MOUNT_POINT = "/mnt/arcade_roms"


def is_mounted() -> bool:
    return subprocess.call(["mountpoint", "-q", MOUNT_POINT]) == 0


def get_ip_info() -> str:
    try:
        out = subprocess.check_output(["hostname", "-I"], text=True, timeout=2).strip()
        return out.split()[0] if out else "offline"
    except Exception:
        return "offline"


def main() -> int:
    if is_mounted():
        return 0

    pygame.init()
    pygame.mouse.set_visible(False)
    try:
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    except Exception:
        screen = pygame.display.set_mode((1280, 720), pygame.FULLSCREEN)
    w, h = screen.get_size()
    if w < 320 or h < 240:
        screen = pygame.display.set_mode((1280, 720), pygame.FULLSCREEN)
        w, h = screen.get_size()
    clock = pygame.time.Clock()

    title_font = pygame.font.SysFont("DejaVu Sans", max(28, w // 28), bold=True)
    body_font = pygame.font.SysFont("DejaVu Sans", max(18, w // 52))
    mono_font = pygame.font.SysFont("DejaVu Sans Mono", max(16, w // 60))

    last_check = 0.0
    ip_addr = get_ip_info()
    dots = 0

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return 0
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return 1

        now = time.monotonic()
        if now - last_check >= 0.5:
            last_check = now
            dots = (dots + 1) % 4
            # Attempt a non-blocking label probe in case drive just finished spinning up
            subprocess.Popen(["sudo", "/usr/local/bin/arcade-mount-roms.sh", "--dev-scan"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if is_mounted():
                pygame.quit()
                return 0
            if int(now) % 5 == 0:
                ip_addr = get_ip_info()

        screen.fill((10, 14, 28))
        margin_x = w // 10
        box_rect = pygame.Rect(margin_x, h // 6, w - 2 * margin_x, h * 2 // 3)
        pygame.draw.rect(screen, (18, 24, 46), box_rect, border_radius=18)
        pygame.draw.rect(screen, (0, 220, 255), box_rect, width=4, border_radius=18)

        lines = [
            (title_font, "EXTERNAL GAME DRIVE NOT DETECTED", (0, 235, 255), -140),
            (body_font, "Please connect your USB hard drive labeled  ARCADE_ROMS", (255, 255, 255), -55),
            (body_font, "to the Raspberry Pi 5 Top Blue USB 3.0 Port.", (210, 220, 240), -15),
            (body_font, "Supported formats:  exFAT  |  NTFS  |  ext4", (255, 210, 90), 40),
            (mono_font, f"Waiting for drive to spin up{'.' * dots:<3}", (120, 255, 160), 105),
            (mono_font, f"SSH Maintenance:  ssh arcade@{ip_addr}  (arcade.local)", (140, 160, 195), 165),
        ]

        cy = h // 2
        for fnt, text, color, dy in lines:
            surf = fnt.render(text, True, color)
            rect = surf.get_rect(center=(w // 2, cy + int(dy * (h / 720.0))))
            screen.blit(surf, rect)

        pygame.display.flip()
        clock.tick(15)


if __name__ == "__main__":
    sys.exit(main())
