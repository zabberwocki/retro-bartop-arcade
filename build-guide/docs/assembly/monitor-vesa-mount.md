---
id: monitor-vesa-mount
title: "3. Monitor VESA Mount (Steps 9B–9D)"
sidebar_label: "3. Monitor VESA Mount"
slug: /assembly/monitor-vesa-mount
---

This universal **9-Part Dual-VESA (`75×75` & `100×100 mm`) Rear Monitor Bridge (`VM1`–`VM9`)** is modeled directly on ILTMS Step 4 (two mirrored depth risers + shortened spanning crossbar + two 90° gusseted L-angle corner brackets + VESA hub + bottom support cradles). It retrofits cleanly onto the back of **Screen Panel (`C`)** without reprinting any existing cabinet panels and fits any monitor **`20–65 mm` deep** with verified zero collisions against Side Panels `SL`/`SR` and Back Panel `B`.

:::note Upgrading From the Earlier 7-Part VESA Kit?
All **38 cabinet panels (`01`–`38`)** and **`VM5`**, **`VM6`**, and **`VM7`** are **100% unchanged** — do **not** reprint them. You only need to reprint **`VM1`**, **`VM2`**, **`VM3`**, and **`VM4`**, plus print the new **`VM8`** & **`VM9`** 90° corner brackets (or print the updated single plate `46_vesa_mount_full_kit_plate.stl`).
:::

---

## Printing the VESA Mount Kit

All 9 pieces print flat on `Z = 0` with **0% supports**, and pack together on **one single `308 × 317 mm` plate** (`46_vesa_mount_full_kit_plate.stl`, `8.0 mm` min spacing) or individually (`39`–`45`, `47`–`48`).

| Code | STL File | Dims (`X × Y × Z mm`) | Vol (`cm³`) | Role |
| --- | --- | --- | --- | --- |
| **`VM1`** | `39_vesa_riser_left.stl` | `118.0 × 110.0 × 24.0` | `160.30` | Mirrored left slotted depth riser (`20–65 mm`, anti-rotation `M4` nut tracks) |
| **`VM2`** | `40_vesa_riser_right.stl` | `118.0 × 110.0 × 24.0` | `160.29` | Mirrored right slotted depth riser (`20–65 mm`, anti-rotation `M4` nut tracks) |
| **`VM3`** | `41_vesa_bar_left.stl` | `195.0 × 60.0 × 16.0` | `133.16` | Shortened crossbar left arm (`370 mm` total span) + captive `M4` nuts |
| **`VM4`** | `42_vesa_bar_right.stl` | `184.85 × 60.0 × 16.0` | `130.95` | Shortened crossbar right arm (`370 mm` total span) + captive `M4` nuts |
| **`VM5`** | `43_vesa_hub_plate.stl` | `132.0 × 132.0 × 10.0` | `158.10` | Dual-VESA `75×75` & `100×100 mm` hub plate *(unchanged)* |
| **`VM6`** | `44_vesa_support_clip_left.stl` | `54.0 × 54.0 × 24.0` | `30.40` | Bottom monitor support cradle Left *(unchanged)* |
| **`VM7`** | `45_vesa_support_clip_right.stl` | `54.0 × 54.0 × 24.0` | `30.41` | Bottom monitor support cradle Right *(unchanged)* |
| **`VM8`** | `47_vesa_corner_bracket_left.stl` | `50.0 × 36.0 × 46.0` | `34.98` | 90° gusseted L-angle corner bracket Left (teardrop `M4` bores) |
| **`VM9`** | `48_vesa_corner_bracket_right.stl` | `50.0 × 36.0 × 46.0` | `34.98` | 90° gusseted L-angle corner bracket Right (teardrop `M4` bores) |
| **`VM1–9`** | `46_vesa_mount_full_kit_plate.stl` | `308.0 × 317.0 × 46.0` | `873.58` | **All 9 parts on 1 plate** (`8.0 mm` min spacing) |

### Recommended Slicer Settings for Structural Brackets
- **Walls / Perimeters**: **`4` walls** (`~1.6–2.0 mm`) for strong bolt slots, `90°` corner flanges, and riser feet.
- **Infill**: **`20% Cross Hatch`** (or `Gyroid`) with `4` top / `4` bottom shells (`0.20 mm` layers, `0.4 mm` or `0.6 mm` nozzle).
- **Supports**: **None (`0%`)** — all `45°` buttresses, `45°` teardrop horizontal bores on `VM8`/`VM9`, anti-rotation nut channels on `VM1`/`VM2`, countersinks, and counterbores print cleanly flat on `Z = 0`.
- **Material**: Use **`PETG`** or **`ASA/ABS`** if your monitor back gets warm during long gaming sessions.

---

## Hardware Required (`M4` Kit)

| Qty | Fastener | Where It Goes |
| --- | --- | --- |
| **4** | `M4 × 25 mm` **flat-head countersunk** screws | Drop into `45°` countersinks on `VM5` front face → bolt `VM5` into `VM3+VM4` rear captive hex nuts |
| **8** | `M4 × 30 mm` **socket-head (or pan-head)** bolts | `4` clamp `VM3`/`VM4` outer slots → `VM8`/`VM9` crossbar flange (front-to-back); `4` clamp `VM8`/`VM9` riser flange sideways → `VM1`/`VM2` depth slots |
| **12** | `M4` **hex nuts** (`7.0 mm` across-flats) | `4` press into `VM3`/`VM4` rear captive pockets; `4` lock the `VM3`/`VM4` ↔ `VM8`/`VM9` crossbar bolts; `4` slide into `VM1`/`VM2` outer anti-rotation hex-nut channels |
| **16** | `M4` **flat washers** (`9 mm` OD) | `4` on `VM5` monitor VESA screws; `8` on `VM3`/`VM4` ↔ `VM8`/`VM9` bolts (`2` per bolt); `4` under bolt heads on `VM8`/`VM9` ↔ `VM1`/`VM2` riser bolts (`1` per bolt — nut seats directly in the `7.4 mm` track) |
| **4** | `M4 × 12 mm` (or `16 mm`) **pan-head** screws | Bolt `VM5` vertical VESA slots into the back of your monitor (`75×75` or `100×100 mm` VESA threaded holes) |

---

## Step 9B: Assemble the 9-Part VESA Bridge & Glue Risers to Panel `C`

<div className="step-pills">
  <span className="part-pill">VM1</span>
  <span className="part-pill">VM2</span>
  <span className="part-pill">VM3</span>
  <span className="part-pill">VM4</span>
  <span className="part-pill">VM5</span>
  <span className="part-pill">VM6</span>
  <span className="part-pill">VM7</span>
  <span className="part-pill">VM8</span>
  <span className="part-pill">VM9</span>
  <span className="tool-pill">2-Part Epoxy / CA Glue</span>
  <span className="tool-pill">2.5 &amp; 3 mm Hex Keys</span>
</div>

![Step 9B: Exploded 9-Part Dual-VESA Mount Assembly Behind Monitor](/img/step_09b_vesa_mount_assembly.png)

1. **Prep `VM3` + `VM4` Shortened Crossbar (`370 mm` Span)**:
   - Press `4 × M4` hex nuts into the rear captive pockets of **`VM3`** and **`VM4`** (`2` per arm near the center seam).
   - Apply glue inside the center puzzle groove and snap **`VM3` + `VM4`** together flat on your desk.
2. **Bolt `VM5` Hub to Your Monitor**:
   - Drop **`4 × M4 × 25 mm` flat-head countersunk screws** into the 4 center countersinks on the *monitor-facing* side of **`VM5`** so their studs poke out the rear (`VM5` side) and the heads sit 100% flush.
   - Align either the **`75×75`** or **`100×100 mm`** vertical slots on **`VM5`** with the VESA holes on your monitor, and bolt **`VM5`** onto the monitor from behind using **`4 × M4 × 12/16 mm` pan-head screws + `4 × M4` washers** (the screw heads tuck inside the recessed `4.5 mm` counterbores).
3. **Bolt Crossbar (`VM3+VM4`) to `VM5` & Pre-Fit `VM8`/`VM9` Corner Brackets**:
   - Slide **`VM3+VM4`** onto the 4 protruding `M4 × 25 mm` studs on the back of **`VM5`** and tighten from the rear into the captive nuts.
   - Position **`VM8`** (Left) and **`VM9`** (Right) against the rear face of **`VM3`** and **`VM4`** so their `46 mm` tall bodies sit neatly between the `4 mm` rear stiffening ribs (`1.0 mm` clearance top and bottom) and their outer riser flanges point straight rearward (`10.0 mm` beyond the ends of `VM3`/`VM4`).
   - Loosely fasten **`VM8`** and **`VM9`** to `VM3`/`VM4`'s outer slots using **`4 × M4 × 30 mm` bolts + `8 × M4` washers (`2` per bolt) + `4 × M4` hex nuts** (front-to-back axis).
4. **Position & Glue Mirrored Risers (`VM1`, `VM2`) + Cradles (`VM6`, `VM7`)**:
   - Lay the monitor face-down against **Screen Panel (`C`)** inside the cabinet, centered behind your cutout window.
   - Check the engraved codes on **`VM1`** (Left) and **`VM2`** (Right): their `24 × 110 mm` glue feet and `45°` buttresses face **OUTWARD** toward Side Panels `SL`/`SR`, presenting **100% flat inner faces** at `X = ±195.0 mm` directly against the outer faces of **`VM8`** and **`VM9`** (with a clean `10.0 mm` side gap clearing `VM3`/`VM4`).
   - Slide **`VM6`** and **`VM7`** tightly under the bottom edge of the monitor (or bezel ledge) so they share the vertical weight load.
   - Lightly trace the exact footprints of `VM1`, `VM2`, `VM6`, and `VM7` on the back of **Panel `C`** with a pencil, remove the monitor assembly, apply **2-part epoxy** into the `0.60 mm` glue channels on `VM1`/`VM2`/`VM6`/`VM7`, and press them onto their traced marks. Let cure fully!

---

## Step 9C: Drop Monitor In & Lock Depth Bolts

<div className="step-pills">
  <span className="part-pill">C1–C4</span>
  <span className="part-pill">VM1–VM9</span>
  <span className="tool-pill">3 mm Hex Key</span>
  <span className="tool-pill">8× M4×30 Bolts</span>
</div>

![Step 9C: Cutaway View of 9-Part VESA Mount Installed Inside Cabinet](/img/step_09c_vesa_in_cabinet.png)

1. Once `VM1`, `VM2`, `VM6`, and `VM7` epoxy has cured on **Panel `C`**, slide **`4 × M4` hex nuts** (`2` per riser) into the open rear ends of **`VM1`** and **`VM2`**'s outer anti-rotation nut tracks (see **Step 9D** below).
2. Lower your monitor (with `VM5` + `VM3+VM4` + `VM8`/`VM9` pre-attached) into the cabinet from the rear opening until the bottom rests cleanly on **`VM6` & `VM7`** and the outer faces of **`VM8`/`VM9`** slide flush against the flat inner faces of **`VM1`/`VM2`**.
3. Gently press the monitor face flush against **Panel `C`**, align the **`VM8`/`VM9`** riser-flange teardrop holes with the `M4` hex nuts waiting in **`VM1`/`VM2`**'s depth slots (`20–65 mm` monitor depth), insert **`4 × M4 × 30 mm` bolts + `4 × M4` washers** (`1` washer under each bolt head), and tighten all 4 sideways depth bolts single-handed from inside the cabinet!
4. Snug the 4 front-to-back `M4 × 30 mm` crossbar bolts on **`VM8`/`VM9`** to lock left-right centering.
5. Need to remove or swap the monitor later? Just loosen the 4 sideways `M4 × 30 mm` depth bolts from inside the cabinet and lift the entire monitor + crossbar assembly straight out through Back Panel **B** — the glued risers stay permanently aligned!

---

## Step 9D: 90° Corner Joint Close-Up (`VM8`/`VM9` & Anti-Rotation Nut Tracks)

<div className="step-pills">
  <span className="part-pill">VM1</span>
  <span className="part-pill">VM3</span>
  <span className="part-pill">VM8</span>
  <span className="part-pill">VM2 / VM4 / VM9</span>
  <span className="tool-pill">4× M4×30 / Side</span>
  <span className="tool-pill">3 mm Hex Key</span>
</div>

![Step 9D: 90-Degree Corner Joint Close-Up Connecting VM3+VM4 to VM1+VM2 via VM8/VM9](/img/step_09d_vesa_corner_closeup.png)

Each corner (`VM1 + VM8 + VM3` on Left; mirrored `VM2 + VM9 + VM4` on Right) cleanly bridges two perpendicular bolt axes with **zero solid interference**:

- **Crossbar-to-Bracket Axis (Front-to-Back)**: **`2 × M4 × 30 mm` bolts + `4 × M4` washers + `2 × M4` hex nuts** per side pass through `VM3`/`VM4`'s horizontal outer slots and `VM8`/`VM9`'s `10 mm` crossbar flange (`45°` teardrop bores), letting you fine-tune horizontal monitor centering while maintaining a **`10.0 mm` side clearance** between the shortened `370 mm` crossbar and `VM1`/`VM2`.
- **Bracket-to-Riser Axis (Sideways, Single-Handed Tightening)**: **`2 × M4 × 30 mm` bolts + `2 × M4` washers** per side pass outward through `VM8`/`VM9`'s `10 mm` riser flange (`45°` central gusset keeps `≥ 11.0 mm` tool clearance around every bolt) straight into **`VM1`/`VM2`**'s `28–111 mm` depth slots.
- **Rear-Entry Anti-Rotation Hex-Nut Tracks (`7.4 × 3.8 mm`)**: Because `VM1`/`VM2`'s outward glue feet sit just `1.66 mm` from Side Panels `SL`/`SR`, you do **not** need to fit a wrench behind the risers. Slide **`2 × M4` hex nuts** into the **open rear entry notches** at the back edge of each riser (works even after gluing `VM1`/`VM2` to Panel `C`!). The `7.4 mm` channel walls capture the nut flats automatically so you tighten every sideways bolt single-handed from the open cabinet interior.
- **Verified Clearances (`20–65 mm` Monitor Depths)**: Sideways `M4 × 30 mm` bolt tips stop at `|X| = 214.2 mm` (**`6.46 mm` clear** of Side Panels `SL`/`SR` at `±220.66 mm`), and the rear of the mount clears Back Panel **B** by **`17.8–19.7 mm`** across the full `20–65 mm` depth range.

**Next:** Continue wiring and finishing in [4. Electronics & Finishing](./electronics-and-finishing).
