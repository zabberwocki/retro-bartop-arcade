---
id: printing-and-slicer-guide
title: 3D Printing, Slicer Settings & Plate Plan
sidebar_label: Print Settings & Manifest
slug: /printing-and-slicer-guide
---

import Tabs from '@theme/Tabs';
import TabItem from '@theme/TabItem';

All 39 STL files live in the `stls/` directory and are already oriented flat on `Z = 0` with **zero supports required**.

## Step 0: Print the Fit-Test Coupon First

Before slicing full cabinet plates, slice and print **`stls/00_fit_test_coupon.stl`** (`112.0 × 100.0 × 12.7 mm`, `91.3 cm³`). It prints 4 small calibration pieces on one bed:

1. **In-plane puzzle tab pair** (Male with `0.50 mm` middle glue pocket + Female with `0.15 mm` registration clearance and `0.35 mm` bottom entry chamfer).
2. **Blind mortise block + `45°` self-supporting tenon block** matching the cross-panel to side-panel joints.

Test the dry press-fit by hand/light mallet tap and verify glue clearance. If your printer/filament runs tight or loose, adjust `FIT_CLEARANCE` in [Customization](./customization) before printing the rest of the cabinet.

---

## Recommended Slicer Settings (Speed + Strength)

:::danger Avoid `0.2 mm` Nozzles & Crossing Infill for PETG
- **Do NOT slice with a `0.2 mm` nozzle preset** (`0.06 mm` layer height) — a single tile will take **34+ hours** (`211` layers). Use a **`0.4 mm` or `0.6 mm` nozzle** instead (`53–64` layers, **~2–3.5 hrs** per plate).
- **Avoid `Grid` and `Triangles` infill with PETG** — lines cross at the same layer height, causing PETG nozzle buildup and mid-print collisions on multi-hour plates.
:::

<Tabs>
  <TabItem value="04mm" label="0.4 mm Nozzle (Balanced / Stock)" default>

| Setting | High-Stress Structural (`Side_L/R`, `A`, `C`) | Low-Stress Enclosures (`B`, `D`, `E`, `F–J`) |
| --- | --- | --- |
| **Layer Height** | `0.20 mm` or `0.24 mm Draft` | `0.24 mm Draft` |
| **Wall Loops** | **`3`** (`~1.25 mm`) | **`3`** (`~1.25 mm`) |
| **Top / Bottom Shells** | `4` top / `4` bottom (`0.8–0.96 mm`) | `4` top / `3` bottom |
| **Sparse Infill Pattern** | **`Cross Hatch`** (or `Adaptive Cubic`) | **`Support Cubic`** (or `Cross Hatch`) |
| **Sparse Infill Density** | **`12%`** | **`8–10%`** |
| **Internal Solid Infill** | **`Rectilinear`** *(keep `Monotonic` on Top/Bottom surfaces only)* | **`Rectilinear`** |
| **Infill Combination** | **Enabled** *(prints sparse infill every 2 layers)* | **Enabled** |
| **Supports** | **None (`0%`)** | **None (`0%`)** |
| **Brim** | None (clean PEI) | `5 mm` outer brim optional on narrow strips `31–36` |

  </TabItem>
  <TabItem value="06mm" label="0.6 mm Nozzle (Fastest Build)">

| Setting | High-Stress Structural (`Side_L/R`, `A`, `C`) | Low-Stress Enclosures (`B`, `D`, `E`, `F–J`) |
| --- | --- | --- |
| **Layer Height** | `0.28 mm` or `0.30 mm Standard` | `0.30 mm` |
| **Wall Loops** | **`2–3`** (`~1.3–1.8 mm`) | **`2`** (`~1.25 mm`) |
| **Top / Bottom Shells** | `3` top / `3` bottom (`0.84–0.9 mm`) | `3` top / `3` bottom |
| **Sparse Infill Pattern** | **`Cross Hatch`** | **`Support Cubic`** |
| **Sparse Infill Density** | **`12%`** | **`8–10%`** |
| **Internal Solid Infill** | **`Rectilinear`** | **`Rectilinear`** |
| **Infill Combination** | Optional *(check nozzle volumetric flow limit)* | Optional |
| **Supports** | **None (`0%`)** | **None (`0%`)** |

  </TabItem>
</Tabs>

---

## 23-Plate Batching Plan (340 × 340 mm Bed)

Every plate below fits within a **`328 × 328 mm`** usable zone (`≥ 6 mm` gap between parts, `≥ 12 mm` total bed margin inside `340 × 340 mm`).

![All 39 STL Tiles Inside 340 x 340 mm Build Plate](/img/04_build_plates_340mm.png)

| Plate | Tiles to Place on Bed | Notes |
| --- | --- | --- |
| **Plate 0** | `00_fit_test_coupon` | **Print first** to verify tolerance |
| **Plate 1** | `13_panel_B_back_top_left` + `29_panel_H_marquee_bottom_left` + `35_panel_J_marquee_trim_side_left` + `36_panel_J_marquee_trim_side_right` | Use `5 mm` brim on `J` strips if needed |
| **Plate 2** | `14_panel_B_back_top_right` + `31_panel_I_marquee_trim_bottom_left` + `33_panel_I_marquee_trim_top_left` + `32_panel_I_marquee_trim_bottom_right` | Group narrow `I` trim strips cleanly |
| **Plate 3** | `11_panel_B_back_bottom_left` + `34_panel_I_marquee_trim_top_right` + `30_panel_H_marquee_bottom_right` | — |
| **Plate 4** | `12_panel_B_back_bottom_right` | — |
| **Plate 5** | `03_side_left_middle` | — |
| **Plate 6** | `07_side_right_middle` | — |
| **Plate 7** | `04_side_left_top` + `19_panel_D_front_left` | — |
| **Plate 8** | `08_side_right_top` + `25_panel_F_marquee_top_left` | — |
| **Plate 9** | `15_panel_C_screen_bottom_left` | — |
| **Plate 10** | `17_panel_C_screen_top_left` + `37_panel_K_marquee_face_left` | Omit `37` if using `1/8"` Lexan |
| **Plate 11** | `21_panel_E_floor_rear_left` + `20_panel_D_front_right` | — |
| **Plate 12** | `23_panel_E_floor_front_left` + `26_panel_F_marquee_top_right` | — |
| **Plate 13** | `27_panel_G_marquee_back_left` + `28_panel_G_marquee_back_right` | — |
| **Plate 14** | `09_panel_A_control_left` + `38_panel_K_marquee_face_right` | Omit `38` if using `1/8"` Lexan |
| **Plate 15** | `06_side_right_bottom_front` | — |
| **Plate 16** | `16_panel_C_screen_bottom_right` | — |
| **Plate 17** | `01_side_left_bottom_rear` | — |
| **Plate 18** | `05_side_right_bottom_rear` | — |
| **Plate 19** | `18_panel_C_screen_top_right` | — |
| **Plate 20** | `22_panel_E_floor_rear_right` | — |
| **Plate 21** | `24_panel_E_floor_front_right` | — |
| **Plate 22** | `10_panel_A_control_right` | — |
| **Plate 23** | `02_side_left_bottom_front` | — |

---

## Complete 39-STL Parts Manifest

Every tile has its **Code** debossed (`0.80 mm` deep; `0.60 mm` on `K1`/`K2`) on the inside/top print face (`Z_print = 12.7 mm`).

| Code | STL File | Panel | Print Dims (`X × Y × Z mm`) | Solid Vol (`cm³`) | Key Features |
| --- | --- | --- | --- | --- | --- |
| `P1/P2/M1/M2` | `00_fit_test_coupon.stl` | Coupon | `112.0 × 100.0 × 12.7` | `91.1` | 4-part calibration test |
| `SL1` | `01_side_left_bottom_rear.stl` | Side L | `231.0 × 226.0 × 28.7` | `615.8` | Rear cleat + floor mortises |
| `SL2` | `02_side_left_bottom_front.stl` | Side L | `216.7 × 210.0 × 28.7` | `437.1` | Control ledge + D/E mortises |
| `SL3` | `03_side_left_middle.stl` | Side L | `229.4 × 265.9 × 28.7` | `638.8` | Middle cleat + screen mortises |
| `SL4` | `04_side_left_top.stl` | Side L | `198.5 × 249.2 × 28.7` | `507.5` | Top cleat + marquee mortises |
| `SR1` | `05_side_right_bottom_rear.stl` | Side R | `214.8 × 226.0 × 28.7` | `602.6` | Mirror of Left bottom rear |
| `SR2` | `06_side_right_bottom_front.stl` | Side R | `232.8 × 210.0 × 28.7` | `450.2` | Mirror of Left bottom front |
| `SR3` | `07_side_right_middle.stl` | Side R | `229.4 × 265.9 × 28.7` | `638.8` | Mirror of Left middle |
| `SR4` | `08_side_right_top.stl` | Side R | `198.5 × 249.2 × 28.7` | `507.4` | Mirror of Left top |
| `A1` | `09_panel_A_control_left.stl` | Panel A | `236.4 × 177.1 × 12.7` | `423.5` | Removable; P1 holes + M4 mounts |
| `A2` | `10_panel_A_control_right.stl` | Panel A | `220.2 × 177.1 × 12.7` | `410.3` | Removable; P2 holes + M4 mounts |
| `B1` | `11_panel_B_back_bottom_left.stl` | Panel B | `236.4 × 284.9 × 12.7` | `795.4` | Removable; cord notch + M4 |
| `B2` | `12_panel_B_back_bottom_right.stl` | Panel B | `220.2 × 284.9 × 12.7` | `782.3` | Removable; cord notch + M4 |
| `B3` | `13_panel_B_back_top_left.stl` | Panel B | `236.4 × 299.8 × 12.7` | `755.0` | Removable; 7 vent slots + M4 |
| `B4` | `14_panel_B_back_top_right.stl` | Panel B | `220.2 × 299.8 × 12.7` | `742.0` | Removable; 7 vent slots + M4 |
| `C1` | `15_panel_C_screen_bottom_left.stl` | Panel C | `241.7 × 231.7 × 12.7` | `608.3` | Solid uncut; blind tenons |
| `C2` | `16_panel_C_screen_bottom_right.stl` | Panel C | `225.5 × 231.7 × 12.7` | `595.1` | Solid uncut; blind tenons |
| `C3` | `17_panel_C_screen_top_left.stl` | Panel C | `241.7 × 215.6 × 12.7` | `608.3` | Solid uncut; blind tenons |
| `C4` | `18_panel_C_screen_top_right.stl` | Panel C | `225.5 × 215.6 × 12.7` | `595.2` | Solid uncut; blind tenons |
| `D1` | `19_panel_D_front_left.stl` | Panel D | `241.7 × 122.7 × 12.7` | `341.7` | Beveled bottom/top; blind tenons |
| `D2` | `20_panel_D_front_right.stl` | Panel D | `225.5 × 122.7 × 12.7` | `328.4` | Beveled bottom/top; blind tenons |
| `E1` | `21_panel_E_floor_rear_left.stl` | Panel E | `241.7 × 190.7 × 12.7` | `500.3` | Blind tenons |
| `E2` | `22_panel_E_floor_rear_right.stl` | Panel E | `225.5 × 190.7 × 12.7` | `487.1` | Blind tenons |
| `E3` | `23_panel_E_floor_front_left.stl` | Panel E | `241.7 × 174.6 × 12.7` | `488.8` | Front bevel; blind tenons |
| `E4` | `24_panel_E_floor_front_right.stl` | Panel E | `225.5 × 174.6 × 12.7` | `475.6` | Front bevel; blind tenons |
| `F1` | `25_panel_F_marquee_top_left.stl` | Panel F | `241.7 × 111.2 × 12.7` | `310.8` | Mitered rear bevel; blind tenons |
| `F2` | `26_panel_F_marquee_top_right.stl` | Panel F | `225.5 × 111.2 × 12.7` | `297.4` | Mitered rear bevel; blind tenons |
| `G1` | `27_panel_G_marquee_back_left.stl` | Panel G | `241.7 × 148.5 × 12.7` | `386.3` | Top/bottom miters; blind tenons |
| `G2` | `28_panel_G_marquee_back_right.stl` | Panel G | `225.5 × 148.5 × 12.7` | `373.0` | Top/bottom miters; blind tenons |
| `H1` | `29_panel_H_marquee_bottom_left.stl` | Panel H | `235.7 × 74.4 × 12.7` | `196.9` | Left speaker grille + M3 mounts |
| `H2` | `30_panel_H_marquee_bottom_right.stl` | Panel H | `225.5 × 74.4 × 12.7` | `194.6` | Right speaker grille + M3 mounts |
| `IB1` | `31_panel_I_marquee_trim_bottom_left.stl` | Panel I | `235.7 × 28.6 × 12.7` | `75.3` | Lower marquee Lexan backing |
| `IB2` | `32_panel_I_marquee_trim_bottom_right.stl` | Panel I | `225.5 × 28.6 × 12.7` | `72.9` | Lower marquee Lexan backing |
| `IT1` | `33_panel_I_marquee_trim_top_left.stl` | Panel I | `235.7 × 28.6 × 12.7` | `75.3` | Upper marquee Lexan backing |
| `IT2` | `34_panel_I_marquee_trim_top_right.stl` | Panel I | `225.5 × 28.6 × 12.7` | `73.0` | Upper marquee Lexan backing |
| `JL` | `35_panel_J_marquee_trim_side_left.stl` | Panel J | `25.4 × 58.3 × 12.7` | `18.8` | Left marquee Lexan side stop |
| `JR` | `36_panel_J_marquee_trim_side_right.stl` | Panel J | `25.4 × 58.3 × 12.7` | `18.8` | Right marquee Lexan side stop |
| `K1` | `37_panel_K_marquee_face_left.stl` | Panel K | `231.4 × 104.3 × 3.0` | `69.7` | Optional 3D-printed marquee face |
| `K2` | `38_panel_K_marquee_face_right.stl` | Panel K | `220.2 × 104.3 × 3.0` | `68.0` | Optional 3D-printed marquee face |
