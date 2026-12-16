---
id: intro
title: Overview & Build Roadmap
sidebar_label: Overview & Specs
slug: /intro
---

Welcome to the complete build guide for the **3D-Printed Bar-Top Arcade Cabinet** — a full **1:1 scale**, puzzle-fitted reconstruction of the *I Like To Make Stuff (ILTMS)* Bar-Top Arcade plans engineered specifically for **340 × 340 × 340 mm** FDM printers (such as the Creality K2 Plus or Voron 350).

![Assembled and Exploded 3D Cabinet Views](/img/03_assembled_3d_views.png)

## Key Specifications

| Specification | Value |
| --- | --- |
| **Assembled Exterior Size** | `466.7 mm (W) × 431.8 mm (D) × 709.3 mm (H)` |
| **Interior Cavity Width** | `441.325 mm` (`17-3/8"`) |
| **Wall / Panel Thickness** | `12.7 mm` (`½"`) structural panels **A–J** · `3.0 mm` optional marquee face **K** |
| **Total STL Files** | `39` watertight STLs (`00_fit_test_coupon.stl` + `38` cabinet tiles) |
| **Largest Print Footprint** | `236.4 × 299.8 × 12.7 mm` (leaves `≥ 40 mm` safety margin inside a `340 × 340 mm` bed) |
| **Total Solid CAD Volume** | `15,572.4 cm³` (`15,434.5 cm³` excluding optional printable Panel **K**) |
| **Estimated Filament** | ~`6.5–8.0 kg` (`PLA+`, `PETG`, or `ASA/ABS`) at 3 walls & 10–12% infill |
| **Print Supports Needed** | **None (`0%`)** — all tiles print flat on `Z = 0` with `≤ 45°` chamfers |

## How the Interlocking Puzzle & Glue Joints Work

Every joint was designed to eliminate messy alignment jigs while giving glue a clean internal pocket instead of squeezing out onto visible show faces:

![Puzzle Tab and 45-Degree Tenon Cross-Section](/img/05_joint_detail_closeup.png)

1. **Dual-Zone In-Plane Puzzle Seams**:
   - **Registration Lands (`Z = 0..2.5 mm` and `Z = 10.2..12.7 mm`)** use a tight **`0.15 mm` per-side clearance** for an immediate pressure-fit snap and to seal the outer faces against glue squeeze-out.
   - **Recessed Glue Channel (`Z = 2.5..10.2 mm`)** steps inward by **`0.50 mm`** across `45°` self-supporting chamfers, forming a `0.65 mm` adhesive pocket inside the joint so pressing pieces together never scrapes the glue dry.
   - **Elephant-Foot Entry Chamfer (`0.35 mm`)** along the `Z = 0` bottom rim of female sockets prevents first-layer squish from binding assembly.
2. **Smooth Outer Side Walls via Blind Mortise-and-Tenon**:
   - Permanent cross-panels (**C, D, E, F, G, H, I_bot, I_top**) lock into **`5.50 mm` deep blind pockets** machined only into the *inside* faces of the Left and Right Side Panels (`01`–`08`), keeping the outside cabinet walls 100% clean.
   - Each **`5.00 mm` tenon** uses a **`45°` self-supporting underside ramp** (zero supports required when printed flat), press-fit end registration bands, and recessed glue grooves.
3. **Tool-Accessible Servicing Panels**:
   - **Control Panel (A)** drops onto integrated side support ledges with `4 × M4` captive hex nut pockets.
   - **Back Panel (B)** bolts flush against integrated rear cleats with `6 × M4` captive hex nut pockets, built-in cooling vents, and a bottom-center power cord arch.

## Build Roadmap

1. **[Gather Tools & Extra Equipment](./tools-and-equipment)**: Confirm you have the required fasteners (`M4`/`M3`), adhesive, clamps, joysticks/buttons, speakers, LED lighting, monitor, and Raspberry Pi / mini PC.
2. **[Print Coupon & 23 Plates](./printing-and-slicer-guide)**: Print `00_fit_test_coupon.stl` (`P1`/`P2`/`M1`/`M2`) first to verify your `0.15 mm` press-fit in your chosen filament, then batch all 38 tiles across 23 plates.
3. **[0. Parts Inventory & Engraved Codes](./assembly/parts-inventory)**: Match every tile's debossed inside code (`SL1`–`K2`) and orientation arrow (`↑`) before gluing.
4. **[Phase 1 — Flat Panel Sub-Assemblies (Steps 1–3)](./assembly/sub-assemblies)**: Snap and glue each split panel flat on your workbench (keeping **A** and **B** separate from the main shell).
5. **[Phase 2 — Captive Nuts & Cabinet Shell (Steps 4–8)](./assembly/cabinet-shell)**: Seat `10 × M4` hex nuts, dry-fit the cross-panels into the Left Side, glue, and clamp the Right Side into place.
6. **[Phase 3 — Electronics & Finishing (Steps 9–11)](./assembly/electronics-and-finishing)**: Install speakers, marquee LEDs & face, monitor, arcade controls on **A**, power strip, and bolt on **B**.
