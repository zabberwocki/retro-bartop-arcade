# Raspberry Pi 5 Bartop Arcade Image (`pi5-bartop-arcade`)

A reproducible, appliance-grade ARM64 (`aarch64`) Raspberry Pi OS Lite (`bookworm`) image pipeline built with Dockerized `pi-gen` for a **2-player Raspberry Pi 5 (4GB) bartop arcade cabinet**.

Power on -> silent custom boot splash (`splash.png` or `splash.mp4`) -> straight into **ES-DE**'s left-to-right horizontal system carousel in Kiosk Mode -> instant search/filter across 9,700+ ROM libraries -> play.

## Download Pre-Built Image

Ready-to-flash ARM64 Raspberry Pi 5 images are published on the [**GitHub Releases**](https://github.com/zabberwocki/retro-bartop-arcade/releases/latest) page:

1. Download **`pi5-bartop-arcade.img.xz`** (and optionally `pi5-bartop-arcade.img.xz.sha256` to verify checksum integrity).
2. Flash to a microSD card using **Raspberry Pi Imager** (**Choose OS** -> **Use custom** -> select `pi5-bartop-arcade.img.xz`). When prompted for **OS Customisation**, choose **No** so it preserves the pre-configured arcade settings.

---

## 3D-Printed Cabinet & Build Guide

Looking to 3D-print the full 1:1 scale interlocking bartop cabinet? Browse the interactive [**3D-Printed Bar-Top Arcade Build Guide**](https://zabberwocki.github.io/retro-bartop-arcade/) for print settings, tools/hardware BOM, and step-by-step illustrated assembly instructions — all 49 print-ready STLs live in [`stls/`](stls/) alongside the parametric Python CAD scripts in the repo root.

![Assembled and Exploded 3D Cabinet Views](build-guide/static/img/03_assembled_3d_views.png)

| 2D Side Cross-Section | Control Panel Layout | Universal VESA Monitor Mount |
| :---: | :---: | :---: |
| ![2D Side Cross-Section](build-guide/static/img/01_side_section_2d.png) | ![Control Panel A Layout](build-guide/static/img/02_control_panel_2d.png) | ![VESA Mount Cutaway](build-guide/static/img/step_09c_vesa_in_cabinet.png) |

---

## 1. Raspberry Pi 5 Physical Port Map

With the Raspberry Pi 5 oriented components-up and USB/Ethernet ports facing you:

```text
+-----------------------------------------------------------------------+
|  [Ethernet]     [ TOP BLUE USB 3.0 ]     [ TOP BLACK USB 2.0 ]        |
|    (RJ45)       External USB HDD         PLAYER 1 Zero Delay Encoder  |
|                 (LABEL=ARCADE_ROMS)      (1f00200000.usb / xhci-hcd.0)|
|                                                                       |
|                 [ BOTTOM BLUE USB 3.0 ]  [ BOTTOM BLACK USB 2.0 ]     |
|                 USB 3.5mm Audio DAC      PLAYER 2 Zero Delay Encoder  |
|                 (if not using HDMI DAC)  (1f00300000.usb / xhci-hcd.1)|
+-----------------------------------------------------------------------+

Side Edge (left to right):
  [ USB-C Power (5V/5A) ]   [ Micro-HDMI 0 (HDMI-A-1) ]   [ Micro-HDMI 1 ]
                                    ^
                      Direct Micro-HDMI-to-HDMI cable here (either port works)
```

> **Tip:** If Player 1 and Player 2 USB cables ever get plugged in backwards inside the closed cabinet, set `SWAP_PLAYERS="1"` in `arcade.conf` on the SD card's FAT32 boot partition (or over SSH). If your joysticks were mounted upside down (180° rotated), set `INVERT_JOYSTICKS="1"` in `arcade.conf` to flip both joysticks in software across ES-DE, RetroArch, and N64.

---

## 2. Control Panel Layout & Hikig Zero Delay Wiring Diagram

### 2.1 Your 14-Button Drilled Deck Assignment

```text
===============================================================================
          [ P1 L1 ] [ P1 R1 ]     [ P1 SELECT ] [ P1 START ]     [ P2 SELECT ] [ P2 START ]
           (Top-Left Pair)          (Top-Center Pair)              (Top-Right Pair)
                                  (Select = Hotkey)              (Select = Coin)


      (O)         ( Y )  ( X )                       (O)         ( Y )  ( X )
   P1 Stick     ( B )  ( A )                      P2 Stick     ( B )  ( A )
===============================================================================
```

- **Player 1 Encoder:** 1 Joystick + **8 Buttons** (4 cluster + Top-Left pair + Top-Center pair)
- **Player 2 Encoder:** 1 Joystick + **6 Buttons** (4 cluster + Top-Right pair)

### 2.2 Exact Hikig Zero Delay USB Encoder (`0079:0006`) Slot Wiring

Both encoders use the **exact same PCB slot convention** so every silkscreen label on your Hikig LED encoder board matches its function:

| Hikig PCB Header Label | Linux Button ID | RetroPad Function | **Player 1 Encoder Wiring** | **Player 2 Encoder Wiring** |
| :--- | :---: | :--- | :--- | :--- |
| **5-Pin `SANWA` Header** | Axes `0` / `1` | Joystick Up/Down/Left/Right | P1 5-Pin Joystick cable | P2 5-Pin Joystick cable |
| **`K1`** *(Slot 1)* | `0` | **B** *(Bottom-Left / Confirm)* | P1 Cluster **Bottom-Left** | P2 Cluster **Bottom-Left** |
| **`K2`** *(Slot 2)* | `1` | **A** *(Bottom-Right / Back)* | P1 Cluster **Bottom-Right** | P2 Cluster **Bottom-Right** |
| **`K3`** *(Slot 3)* | `2` | **Y** *(Top-Left)* | P1 Cluster **Top-Left** | P2 Cluster **Top-Left** |
| **`K4`** *(Slot 4)* | `3` | **X** *(Top-Right)* | P1 Cluster **Top-Right** | P2 Cluster **Top-Right** |
| **`L2`** *(Slot 5)* | `4` | *(Unused L2)* | *Leave empty* | *Leave empty* |
| **`R2`** *(Slot 6)* | `5` | *(Unused R2)* | *Leave empty* | *Leave empty* |
| **`L1`** *(Slot 7)* | `6` | **L1** *(Left Shoulder)* | **Top-Left Pair (Left button)** | *Leave empty* |
| **`R1`** *(Slot 8)* | `7` | **R1** *(Right Shoulder)* | **Top-Left Pair (Right button)** | *Leave empty* |
| **`SE`** *(Slot 9)* | `8` | **Select / Coin / Hotkey** | **Top-Center Pair (Left button)** | **Top-Right Pair (Left button)** |
| **`ST`** *(Slot 10)* | `9` | **Start** | **Top-Center Pair (Right button)** | **Top-Right Pair (Right button)** |
| **`K11` / `K12`** | `10` / `11` | *(Unused)* | *Leave empty* | *Leave empty* |

> **Joystick Orientation Check:** Plug the 5-pin ribbon into the Zero Delay `SANWA` 5-pin header. If directions are inverted when mounted under the wood deck, rotate the joystick base 180° (or run `evtest` / `jstest /dev/input/arcade-p1-js` over SSH to verify `Up = -1`, `Down = +1`, `Left = -0`, `Right = +0`).
> **LED Button Polarity:** With Hikig 3-pin JST cables, if a button works when pressed but its LED doesn't light up, flip the 2 spade connectors on the button's LED +/- microswitch tabs.

---

### 2.3 Hotkeys & Per-System Control Reference

#### Global Hotkeys (Hold **Player 1 `Select`** + Press Button)
| Combo (Player 1) | Action |
| :--- | :--- |
| **`Select + Start`** | **Exit Game** immediately back to the ES-DE carousel |
| **`Select + X`** *(Cluster Top-Right)* | Open/Close **RetroArch Quick Menu** |
| **`Select + R1`** *(Top-Left Right)* | **Save State** (saved to external HDD `/states`) |
| **`Select + L1`** *(Top-Left Left)* | **Load State** |

#### ES-DE Carousel & Game Browser Controls
| Input | Action |
| :--- | :--- |
| **Joystick Left / Right** | Scroll horizontal platform carousel |
| **`B`** *(Cluster Bottom-Left / `K1`)* | Enter selected platform / Launch selected game |
| **`A`** *(Cluster Bottom-Right / `K2`)* | Back to platform carousel |
| **`Select`** *(Top-Center Left)* | Open fast **Search / Filter / Jump-to-Letter** menu |
| **`L1` / `R1`** | Page Up / Page Down fast scroll through 9,700+ titles |
| **`A, A, B, B, A`** *(Unlock Sequence)* | Unlock full ES-DE admin settings from Kiosk Mode until reboot |

#### Special Console Mappings (Pre-Configured)
- **Nintendo 64 (`mupen64plus_next`):**
  - P1 & P2 Joysticks are mapped directly to the **N64 3D Analog Stick** by default.
  - **`L1`** = **`Z` Trigger**, **`R1`** = **`R` Shoulder**, **`B`** = N64 `A`, **`Y`** = N64 `B`, **`A` / `X`** = C-Buttons.
- **Nintendo DS (`melondsds`):**
  - Configured with **Hybrid / Side-by-Side** screen layouts.
  - Tap **Player 1 `Select`** once during gameplay to **instantly swap/cycle DS screens** (`Hybrid Top` -> `Hybrid Bottom` -> `Side-by-Side`). Holding `Select + Start` still exits cleanly.
  - Joystick moves the virtual stylus in touch mode.
- **DOS (`dosbox_pure`):**
  - Automatic Gamepad-to-Keyboard mapping enabled out of the box.
  - Tap **Player 1 `Select`** once during gameplay to toggle the **On-Screen Virtual Keyboard & Custom Key Mapper** right on the arcade monitor.

---

## 3. External USB Hard Drive Setup (`ARCADE_ROMS`)

### 3.1 Filesystem & Drive Label
1. Format (or keep) your external USB hard drive as **`exFAT`**, **`NTFS`**, or **`ext4`**.
   *(NTFS drives are mounted automatically via Linux's high-performance in-kernel `ntfs3` driver—not slow FUSE `ntfs-3g`—so 9,700-ROM folders scan rapidly.)*
2. Set the drive's **Volume Label** to exact uppercase:
   ```text
   ARCADE_ROMS
   ```
   - **Windows:** Right-click drive in Explorer -> *Properties* -> type `ARCADE_ROMS` -> *OK* (or `label E: ARCADE_ROMS`).
   - **Linux:** `sudo exfatlabel /dev/sdX1 ARCADE_ROMS` / `sudo ntfslabel /dev/sdX1 ARCADE_ROMS` / `sudo e2label /dev/sdX1 ARCADE_ROMS`.

### 3.2 Required Folder Structure on `ARCADE_ROMS`
When plugged in at boot, any missing folders below are automatically created on the drive:

```text
ARCADE_ROMS/
├── bios/                   # Console BIOS files (see table below)
├── saves/                  # Battery/SRAM game saves (sorted per core)
├── states/                 # RetroArch save states (sorted per core)
├── gamelists/              # ES-DE metadata & favorites (persists across OS reflashes)
├── downloaded_media/       # Scraped boxart, marquees, screenshots, and video previews
└── roms/
    ├── dos/                # .zip, .dosz, .exe, .bat, .conf, .iso, .cue
    ├── gbc/                # .gbc, .gb, .zip, .7z
    ├── gba/                # .gba, .zip, .7z
    ├── nes/                # .nes, .fds, .zip, .7z
    ├── n64/                # .z64, .n64, .v64, .zip, .7z
    ├── nds/                # .nds, .dsi, .zip, .7z
    ├── psx/                # .chd (recommended), .pbp, .cue/.bin, .m3u, .iso
    ├── genesis/            # .md, .gen, .smd, .bin, .chd, .zip, .7z
    ├── snes/               # .sfc, .smc, .zip, .7z
    ├── arcade/             # Optional drop-in Arcade ROMs (FBNeo / MAME 2003-Plus)
    ├── fbneo/              # Optional FinalBurn Neo ROMs
    └── mame/               # Optional MAME 2003-Plus ROMs
```

### 3.3 Required & Optional BIOS Files (`ARCADE_ROMS/bios/`)
Place BIOS files directly in the root of `ARCADE_ROMS/bios/` (not in subfolders):

| System | Core | Exact Filename(s) in `/bios/` | Notes |
| :--- | :--- | :--- | :--- |
| **PSOne** | `swanstation` / `pcsx_rearmed` | `scph5501.bin` *(US)*, `scph5500.bin` *(JP)*, `scph5502.bin` *(EU)* | Lowercase filenames required on Linux! |
| **Nintendo DS** | `melondsds` | `bios7.bin`, `bios9.bin`, `firmware.bin` | Optional for FreeBIOS boot; required for full DSi/firmware compatibility |
| **GBA** | `mgba` | `gba_bios.bin` | Optional (mGBA has built-in HLE BIOS) |
| **GBC** | `gambatte` | `gbc_bios.bin` | Optional (enables original boot animation) |
| **Sega CD** | `genesis_plus_gx` | `bios_CD_U.bin`, `bios_CD_E.bin`, `bios_CD_J.bin` | Optional (only if playing Sega CD `.chd`/`.cue` titles in `genesis/`) |

---

## 4. Zero-Rebuild Customization (Splash, Display, Audio, Wi-Fi & Read-Only Lock)

Insert the flashed microSD card into any Windows/Mac/Linux PC and open the FAT32 **`bootfs`** partition:

### 4.1 Swapping the Custom Boot Splash Screen
- **Static Image:** Replace **`splash.png`** in the root of the boot partition (1920x1080 or 4:3 PNG; automatically centered and aspect-scaled without stretching, and synced into early-boot Plymouth automatically).
- **Animated Video Intro:** Drop a **`splash.mp4`** file (H.264 `.mp4`, e.g. 5–8 seconds) into the root of the boot partition. When present, the cabinet plays `splash.mp4` with hardware DRM acceleration before transitioning into the carousel. Delete `splash.mp4` anytime to revert to `splash.png`.

### 4.2 Forcing 4:3 / 16:9 Display Resolutions (`arcade.conf` or `config.txt`)
By default (`DISPLAY_MODE="auto"`), both Micro-HDMI ports dynamically detect your monitor's native HDMI EDID resolution when using a Micro-HDMI-to-HDMI cable.

To force a specific resolution (for example, on an older monitor or adapter with missing EDID), open **`arcade.conf`** on the boot partition and set `DISPLAY_MODE`:
```ini
# Common 4:3 / 5:4 VGA Monitors:
DISPLAY_MODE="1024x768@60"
# or "1280x960@60" / "1280x1024@60"

# Common 16:9 Monitors:
# DISPLAY_MODE="1920x1080@60"
# DISPLAY_MODE="1366x768@60"
```
*(Alternatively, uncomment one of the `#arcade_video_mode=...` presets at the bottom of `config.txt`.)*

### 4.3 Switching Audio Output (HDMI Extractor vs. USB 3.5mm DAC)
- **Via SD Card (`arcade.conf`):** Set `AUDIO_OUTPUT="auto"` (prefers USB DAC when plugged in, else HDMI), `"usb"`, or `"hdmi"`, plus `AUDIO_VOLUME="85"`.
- **Live over SSH:**
  ```bash
  arcade-audio status
  sudo arcade-audio usb 85
  sudo arcade-audio hdmi 85
  sudo arcade-audio auto
  ```

### 4.4 Headless SSH & Read-Only SD Card Protection
- **SSH Login:** Enabled out of the box at `ssh arcade@arcade.local` (default password: `arcade`). You can pre-fill `WIFI_SSID`, `WIFI_PASSWORD`, and `SSH_AUTHORIZED_KEY` in `arcade.conf` before first boot.
- **Hard Power-Switch Protection:** By default, `/tmp`, `/var/tmp`, and `/var/log` run entirely in RAM (`tmpfs`), swap is disabled, and all saves/states live on `ARCADE_ROMS`. Once your setup is finalized, lock the SD card root filesystem in full **OverlayFS Read-Only Mode**:
  ```bash
  sudo arcade-readonly enable
  sudo reboot
  ```
  *(Game saves, save states, and favorites on the external USB drive continue saving normally! Run `sudo arcade-readonly disable && sudo reboot` anytime you want to make persistent OS changes.)*

---

## 5. Building the Flashable `.img.xz` Image

On any Ubuntu/Debian host with Docker installed (`docker.io git curl xz-utils qemu-user-binfmt binfmt-support`, or `qemu-user-static` on older releases):

```bash
sudo ./build.sh
```

For fast iterative rebuilds of only `stage-arcade` after a previous build (skipping `stage0`–`stage2`):

```bash
sudo ./build.sh --continue
```

The reproducible pipeline registers QEMU `aarch64` `binfmt_misc`, clones `RPi-Distro/pi-gen` (`bookworm-arm64`), injects `stage-arcade`, builds Raspberry Pi OS Lite 64-bit with RetroArch, all ARM64 Libretro cores, and ES-DE, and outputs:
- `deploy/pi5-bartop-arcade.img.xz`
- `deploy/pi5-bartop-arcade.img.xz.sha256`

Flash `deploy/pi5-bartop-arcade.img.xz` directly to a 16GB+ microSD card using **Balena Etcher** or **Raspberry Pi Imager** (*Choose OS -> Use custom -> select `.img.xz` -> select "No" if asked to apply OS customisation settings so silent boot settings remain intact*).
