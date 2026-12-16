---
id: parts-inventory
title: "0. Parts Inventory & Engraved Codes"
sidebar_label: "0. Parts Inventory"
slug: /assembly/parts-inventory
---

Every single piece has its **part code debossed (`0.80 mm` deep; `0.60 mm` on K)** on the **inside / hidden face** (`Z_print = 12.7 mm` top face off your build plate). Outer show faces stay 100% smooth.

- **Orientation Arrow (`↑`)**: On upright/directional tiles (`SL1–SL4`, `SR1–SR4`, `B1–B4`, `C1–C4`, `D1–D2`, `E1–E4`, `G1–G2`, `K1–K2`), the engraved `↑` points toward **TOP (`+Z`)** (or **FRONT** on Floor `E`).
- **Right Side (`SR1–SR4`) vs. Left Side (`SL1–SL4`)**: `SL` and `SR` are mirror opposites; check the engraved code on the inner wall so you never swap Left and Right.

![Complete 38-Piece Visual Parts Inventory](/img/step_00_parts_index.png)

## Master Check-Off Table (All 49 STLs)

| Engraved Code | STL Filename | Dimensions (`mm`) | Qty | Role & Assembly Phase |
| --- | --- | --- | --- | --- |
| **`P1 / P2 / M1 / M2`** | `00_fit_test_coupon.stl` | `112 × 100 × 12.7` | 4 blocks | Fit-test coupon (Step 0) |
| **`SL1`** | `01_side_left_bottom_rear.stl` | `231 × 226 × 28.7` | 1 | Left Side Bottom-Rear + Cleat (Step 1) |
| **`SL2`** | `02_side_left_bottom_front.stl` | `217 × 210 × 28.7` | 1 | Left Side Bottom-Front + Ledge (Step 1) |
| **`SL3`** | `03_side_left_middle.stl` | `229 × 266 × 28.7` | 1 | Left Side Middle + Cleat (Step 1) |
| **`SL4`** | `04_side_left_top.stl` | `198 × 249 × 28.7` | 1 | Left Side Top + Marquee Pockets (Step 1) |
| **`SR1`** | `05_side_right_bottom_rear.stl` | `215 × 226 × 28.7` | 1 | Right Side Bottom-Rear + Cleat (Step 1) |
| **`SR2`** | `06_side_right_bottom_front.stl` | `233 × 210 × 28.7` | 1 | Right Side Bottom-Front + Ledge (Step 1) |
| **`SR3`** | `07_side_right_middle.stl` | `229 × 266 × 28.7` | 1 | Right Side Middle + Cleat (Step 1) |
| **`SR4`** | `08_side_right_top.stl` | `198 × 249 × 28.7` | 1 | Right Side Top + Marquee Pockets (Step 1) |
| **`A1`** | `09_panel_A_control_left.stl` | `236 × 177 × 12.7` | 1 | Control Panel Left (Step 2, **Removable**) |
| **`A2`** | `10_panel_A_control_right.stl` | `220 × 177 × 12.7` | 1 | Control Panel Right (Step 2, **Removable**) |
| **`B1`** | `11_panel_B_back_bottom_left.stl` | `236 × 285 × 12.7` | 1 | Back Panel Bottom-Left + Cord Arch (Step 3, **Removable**) |
| **`B2`** | `12_panel_B_back_bottom_right.stl` | `220 × 285 × 12.7` | 1 | Back Panel Bottom-Right + Cord Arch (Step 3, **Removable**) |
| **`B3`** | `13_panel_B_back_top_left.stl` | `236 × 300 × 12.7` | 1 | Back Panel Top-Left + Vents (Step 3, **Removable**) |
| **`B4`** | `14_panel_B_back_top_right.stl` | `220 × 300 × 12.7` | 1 | Back Panel Top-Right + Vents (Step 3, **Removable**) |
| **`C1`** | `15_panel_C_screen_bottom_left.stl` | `242 × 232 × 12.7` | 1 | Screen Panel Bottom-Left (Step 3) |
| **`C2`** | `16_panel_C_screen_bottom_right.stl` | `226 × 232 × 12.7` | 1 | Screen Panel Bottom-Right (Step 3) |
| **`C3`** | `17_panel_C_screen_top_left.stl` | `242 × 216 × 12.7` | 1 | Screen Panel Top-Left (Step 3) |
| **`C4`** | `18_panel_C_screen_top_right.stl` | `226 × 216 × 12.7` | 1 | Screen Panel Top-Right (Step 3) |
| **`D1`** | `19_panel_D_front_left.stl` | `242 × 123 × 12.7` | 1 | Front Apron Left (Step 2) |
| **`D2`** | `20_panel_D_front_right.stl` | `226 × 123 × 12.7` | 1 | Front Apron Right (Step 2) |
| **`E1`** | `21_panel_E_floor_rear_left.stl` | `242 × 191 × 12.7` | 1 | Floor Rear-Left (Step 3) |
| **`E2`** | `22_panel_E_floor_rear_right.stl` | `226 × 191 × 12.7` | 1 | Floor Rear-Right (Step 3) |
| **`E3`** | `23_panel_E_floor_front_left.stl` | `242 × 175 × 12.7` | 1 | Floor Front-Left (Step 3) |
| **`E4`** | `24_panel_E_floor_front_right.stl` | `226 × 175 × 12.7` | 1 | Floor Front-Right (Step 3) |
| **`F1`** | `25_panel_F_marquee_top_left.stl` | `242 × 111 × 12.7` | 1 | Marquee Top Left (Step 2) |
| **`F2`** | `26_panel_F_marquee_top_right.stl` | `226 × 111 × 12.7` | 1 | Marquee Top Right (Step 2) |
| **`G1`** | `27_panel_G_marquee_back_left.stl` | `242 × 149 × 12.7` | 1 | Marquee Back Left (Step 2) |
| **`G2`** | `28_panel_G_marquee_back_right.stl` | `226 × 149 × 12.7` | 1 | Marquee Back Right (Step 2) |
| **`H1`** | `29_panel_H_marquee_bottom_left.stl` | `236 × 74 × 12.7` | 1 | Marquee Bottom Left + Speaker Grille (Step 2) |
| **`H2`** | `30_panel_H_marquee_bottom_right.stl` | `226 × 74 × 12.7` | 1 | Marquee Bottom Right + Speaker Grille (Step 2) |
| **`IB1`** | `31_panel_I_marquee_trim_bottom_left.stl` | `236 × 29 × 12.7` | 1 | Marquee Lower Trim Left (Step 2) |
| **`IB2`** | `32_panel_I_marquee_trim_bottom_right.stl` | `226 × 29 × 12.7` | 1 | Marquee Lower Trim Right (Step 2) |
| **`IT1`** | `33_panel_I_marquee_trim_top_left.stl` | `236 × 29 × 12.7` | 1 | Marquee Upper Trim Left (Step 2) |
| **`IT2`** | `34_panel_I_marquee_trim_top_right.stl` | `226 × 29 × 12.7` | 1 | Marquee Upper Trim Right (Step 2) |
| **`JL`** | `35_panel_J_marquee_trim_side_left.stl` | `25 × 58 × 12.7` | 1 | Marquee Left Side Stop (Step 8) |
| **`JR`** | `36_panel_J_marquee_trim_side_right.stl` | `25 × 58 × 12.7` | 1 | Marquee Right Side Stop (Step 8) |
| **`K1`** | `37_panel_K_marquee_face_left.stl` | `231 × 104 × 3.0` | 1 | Optional Printed Marquee Left (Step 2) |
| **`K2`** | `38_panel_K_marquee_face_right.stl` | `220 × 104 × 3.0` | 1 | Optional Printed Marquee Right (Step 2) |
| **`VM1`** | `39_vesa_riser_left.stl` | `118 × 110 × 24.0` | 1 | VESA Mirrored Slotted Riser Left (`20–65 mm`, nut tracks; Steps 9B–9D) |
| **`VM2`** | `40_vesa_riser_right.stl` | `118 × 110 × 24.0` | 1 | VESA Mirrored Slotted Riser Right (`20–65 mm`, nut tracks; Steps 9B–9D) |
| **`VM3`** | `41_vesa_bar_left.stl` | `195 × 60 × 16.0` | 1 | VESA Shortened Crossbar Left Arm (`370 mm` span; Steps 9B–9D) |
| **`VM4`** | `42_vesa_bar_right.stl` | `184.85 × 60 × 16.0` | 1 | VESA Shortened Crossbar Right Arm (`370 mm` span; Steps 9B–9D) |
| **`VM5`** | `43_vesa_hub_plate.stl` | `132 × 132 × 10.0` | 1 | Dual-VESA `75×75` & `100×100` Hub (Step 9B) |
| **`VM6`** | `44_vesa_support_clip_left.stl` | `54 × 54 × 24.0` | 1 | Bottom Monitor Cradle Left (Step 9B) |
| **`VM7`** | `45_vesa_support_clip_right.stl` | `54 × 54 × 24.0` | 1 | Bottom Monitor Cradle Right (Step 9B) |
| **`VM8`** | `47_vesa_corner_bracket_left.stl` | `50 × 36 × 46.0` | 1 | 90° Gusseted L-Angle Corner Bracket Left (Steps 9B–9D) |
| **`VM9`** | `48_vesa_corner_bracket_right.stl` | `50 × 36 × 46.0` | 1 | 90° Gusseted L-Angle Corner Bracket Right (Steps 9B–9D) |
| **`VM1–9`** | `46_vesa_mount_full_kit_plate.stl` | `308 × 317 × 46.0` | 1 plate | Combined 9-piece VESA Kit on 1 Bed (`8.0 mm` spacing) |

**Next:** Start assembly with [Phase 1: Flat Panel Sub-Assemblies (Steps 1–3)](./sub-assemblies).
