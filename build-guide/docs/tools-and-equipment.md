---
id: tools-and-equipment
title: Tools, Hardware & Extra Equipment
sidebar_label: Tools & Extra Equipment
slug: /tools-and-equipment
---

Use this checklist before starting your prints so every fastener, adhesive, tool, and arcade electronics component is ready when assembly begins.

## 1. 3D Printing Equipment & Consumables

| Item | Requirement / Recommendation | Notes |
| --- | --- | --- |
| **3D Printer** | Build volume **`≥ 340 × 340 × 340 mm`** (e.g., Creality K2 Plus, Voron 350) | Largest tile is `236.4 × 299.8 mm` (`≥ 40 mm` bed margin) |
| **Nozzle** | **`0.4 mm`** (stock) or **`0.6 mm`** hardened/brass nozzle | **Do not use a `0.2 mm` nozzle** (takes ~34+ hrs per tile) |
| **Structural Filament** | **`7–8 kg`** total of **`PLA+`**, **`PETG`**, or **`ASA/ABS`** | Choose PETG or ASA if using a warm room or hot mini PC |
| **Translucent Filament** | **`~150 g`** white/translucent filament *(optional)* | Only needed if printing 3.0 mm Marquee Face **K** instead of Lexan |
| **Filament Dryer** | Active dry box / dryer *(strongly recommended for PETG/ASA)* | Keeps multi-hour plates string-free and dimensionally accurate |
| **Textured PEI Plate** | Standard magnetic PEI sheet + 99% IPA for bed cleaning | Large flat `299 mm` panels need clean PEI adhesion to avoid corner lift |

---

## 2. Hand Tools & Workshop Supplies

### Adhesives (Pick One Primary System)

| Adhesive Type | Cure Speed | Gap-Filling | Best For |
| --- | --- | --- | --- |
| **Medium-Viscosity CA Superglue + Activator** | Seconds (with mist) | Good (`0.50 mm` channels) | Fast flat panel sub-assemblies (`PLA+` / `PETG`); use **precision needle tips** |
| **2-Part Structural Epoxy (5-min or 15-min)** | 5–15 min open time | Excellent | **Main cabinet shell** (`Side_L` + cross-panels + `Side_R`) where you need working time to align all tenons before clamping |
| **3D Gloop! / Plastic Solvent Weld** | 5–15 min set | Medium | Permanent chemical bond matched to `PLA` or `PETG` |

:::tip Keep Glue Off Show Faces
Apply adhesive inside the **recessed `0.50 mm` middle glue channels** and inside blind mortise pockets—avoid coating the outer `2.5 mm` top/bottom registration lands so excess glue stays trapped internally.
:::

### Assembly & Prep Tools

- **Rubber Mallet** (or dead-blow hammer + scrap wood block) — seats snug `0.15 mm` press-fit puzzle tabs and mortise-and-tenon joints without marring plastic.
- **4 to 6 Bar Clamps (`≥ 500 mm` / `20"` reach)** + scrap cardboard/wood pads — pulls the Left and Right Side Panels (`466.7 mm` total width) dead tight across all cross-panel tenons while glue cures.
- **Hex Keys / Allen Drivers (`3.0 mm`, `2.5 mm` & `2.0 mm`)** — for `M4` socket-head VESA bolts (`3.0 mm` hex), `M4` flat-head countersunk cabinet/VESA screws (`2.5 mm` hex), and `M3` speaker hardware (`2.0 mm` hex).
- **Flush Cutters & Deburring Tool** — cleans any brim edges or stray first-layer wisps inside mortise mouths and puzzle sockets.
- **Sandpaper (`220` and `400` grit)** — optional light tuning on puzzle registration lands if a print runs slightly tight.
- **Digital Calipers** — for checking `00_fit_test_coupon.stl` clearance and measuring your monitor bezel opening.
- **Painter's Tape & Flat Weights** (books, barbell plates, or flat marble/MDF board) — keeps split panel seams dead flat on the table while curing.
- **99% Isopropyl Alcohol (IPA) & Microfiber Cloths** — degreases mating joints before gluing and cleans PEI build plates.
- **Wire Strippers / Crimpers & Phillips Screwdriver** — wiring buttons, speakers, and mounting the joystick/monitor brackets.
- **Zip Ties & Adhesive Cable Clips** — keeps internal USB encoder and power wiring neat away from cooling fans.

---

## 3. Fasteners & Mechanical Hardware BOM

| Qty | Item | Exact Fitment in CAD |
| --- | --- | --- |
| **10** | **`M4 × 20 mm`** flat-head / countersunk machine screws | `4` secure Control Panel **A** to integrated ledges; `6` secure Back Panel **B** to rear cleats |
| **10** | **`M4`** standard hex nuts (`7.0 mm` across-flats) | Press-fit into `7.2 mm` AF × `3.6 mm` deep captive pockets on Side Panels |
| **4** | **`M4 × 25 mm`** flat-head countersunk screws *(VESA Mount)* | Drop into `VM5` front `45°` countersinks → `VM3+VM4` rear captive hex nuts |
| **8** | **`M4 × 30 mm`** socket-head (or pan-head) bolts *(VESA Mount)* | `4` clamp `VM3`/`VM4` outer slots → `VM8`/`VM9` crossbar flange; `4` clamp `VM8`/`VM9` riser flange sideways → `VM1`/`VM2` depth slots |
| **12** | **`M4`** standard hex nuts *(VESA Mount)* | `4` captive inside `VM3`/`VM4`; `4` on `VM8`/`VM9` crossbar flange rear; `4` slid into `VM1`/`VM2` outer anti-rotation hex-nut channels |
| **16** | **`M4`** flat washers (`9 mm` OD) *(VESA Mount)* | `4` on `VM5` monitor VESA screws; `8` on `VM3`/`VM4` ↔ `VM8`/`VM9` bolts (`2` per bolt); `4` under bolt heads on `VM8`/`VM9` ↔ `VM1`/`VM2` riser bolts (`1` per bolt) |
| **4** | **`M4 × 12 mm`** (or `16 mm`) pan-head screws *(VESA Mount)* | Bolt `VM5` vertical VESA slots into your monitor's `75×75` or `100×100 mm` VESA threaded holes |
| **8** | **`M3 × 16 mm`** screws + **`8 × M3`** hex nuts *(optional)* | Mount stereo 2" speakers behind Panel **H** (`42 × 34 mm` hole pattern) |
| **1** | **`1/8"` (`3.175 mm`) Lexan / Acrylic Sheet (`4" × 17-3/8"` / `101.6 × 441.3 mm`)** | Sits in the `3.4 mm` marquee front recess *(skip if printing Panel **K** tiles `37` & `38`)* |
| **4** | Stick-on **non-slip rubber feet** *(optional)* | Protects tabletops and prevents sliding during intense 2-player matches |

---

## 4. Arcade Electronics & Extra Equipment

To turn the empty 3D-printed enclosure into a playable arcade machine, plan for these extra components:

### Compute & Software
- **Raspberry Pi 4 / Pi 5** (with power supply, microSD card, and micro-HDMI cable) **or** a compact mini PC / old SFF board.
- **Arcade OS**: Flash this project's pre-built **[Raspberry Pi 5 Bartop Arcade Image (`pi5-bartop-arcade`)](https://github.com/zabberwocki/retro-bartop-arcade/releases/latest)** (ES-DE Kiosk Mode + RetroArch + dual Zero Delay encoder support out of the box), or use RetroPie, Batocera, or Recalbox.

:::tip Ready-to-Flash Pi 5 Image & Wiring Guide
If you're building with a Raspberry Pi 5 and dual Hikig Zero Delay USB encoders, see the [repository README](https://github.com/zabberwocki/retro-bartop-arcade#readme) for the pre-built `.img.xz` download, exact encoder slot wiring table, USB port map, and external `ARCADE_ROMS` drive setup.
:::

### Display & Mounting
- **Monitor**: A **`17"`** or decased **`19"`** `4:3`/`5:4` LCD, or a **`15.6"`–`17.3"`** `16:9` widescreen panel.
  - Note: **Panel C (`Screen`)** is exported **solid uncut** by default because every monitor bezel differs. See [Customization & Regenerating STLs](./customization) to enter your monitor's exact window dimensions and regenerate Panel **C**, or cut the opening manually after gluing Panel **C**'s 4 tiles together.
- **Rear Monitor Brace**: Use the included printable **[Universal Dual-VESA Mount Kit (`VM1`–`VM9`)](./assembly/monitor-vesa-mount)** (`39`–`48`, fits both `75×75` & `100×100 mm` VESA monitors `20–65 mm` deep with zero modification to existing cabinet prints).

### 2-Player Controls (Matches PDF Page 19 Hole Layout)
- **2 × Arcade Joysticks** (Sanwa JLF / Zippyy / standard 8-way stick) — fits the **`25.4 mm` (`1"`)** shaft holes on Panel **A** (`4 ×` mounting screws each underside).
- **8 × `30 mm` Action Pushbuttons** (4 per player) — fits the **`30.0 mm`** main action holes.
- **6 × `28.6 mm` (`1-1/8"`) Utility Pushbuttons** (Player 1/2 Start, Coin, Exit/Hotkey) — fits the **`28.6 mm`** upper row holes.
- **2 × "Zero Delay" USB Arcade Encoders** + pre-crimped `4.8 mm` / `2.8 mm` quick-disconnect wire harnesses (plugs directly into Pi/PC via USB).

### Audio, Lighting & Power
- **Stereo Speakers**: **2 × 2" (`50 mm`)** round/square speakers matching Panel **H**'s `Ø38 mm` grilles and `42 × 34 mm` M3 bolt pattern.
- **Compact Audio Amplifier**: e.g., **PAM8403** (`5V` USB-powered) or **TPA3116** (`12V`) mini stereo amp + `3.5 mm` AUX cable from monitor/Pi.
- **Marquee Lighting**: **`5V` or `12V` cool-white LED strip** (~`400 mm` long) stuck inside the marquee box (`G` / `F` / `I`), plus your printed translucent marquee graphic behind Lexan/Panel **K**.
- **Compact 3–4 Outlet Power Strip**: Sits neatly on **Floor Panel (E)** inside the cabinet so a **single power cord** exits cleanly through **Back Panel (B)**'s bottom-center arch (`26 × 24 mm`).
