---
id: customization
title: Customizing & Regenerating STLs
sidebar_label: Customization & CAD Script
slug: /customization
---

Every STL in this build is generated deterministically from `ILTMS-Bar-Top-Arcade-Plans-v21gyn.pdf` using `generate_arcade_stls.py` (in the project root). If you want to adjust tolerances, cut a specific monitor opening in Screen Panel **C**, or resize button holes, you can change a few top-level constants and regenerate all STLs in seconds.

## 1. Key Parameters in `generate_arcade_stls.py`

Open `generate_arcade_stls.py` in your editor and adjust any constant at the top of the file:

```python
# Joint tolerances & glue channels (test with 00_fit_test_coupon.stl first!)
FIT_CLEARANCE = 0.15       # Per-side slip/press-fit clearance on registration lands
GLUE_CHANNEL_DEPTH = 0.50  # Recessed middle pocket depth for adhesive
REMOVABLE_CLEARANCE = 0.30 # Gap around removable Control (A) and Back (B) panels

# Screen Panel (C) cutout parameters (0.0 = solid uncut panel)
SCREEN_CUTOUT_W = 0.0      # Monitor viewing width in mm (e.g., 340.0 for 17" 4:3)
SCREEN_CUTOUT_H = 0.0      # Monitor viewing height in mm (e.g., 272.0 for 17" 4:3)
SCREEN_TOP_MARGIN = 50.0   # Distance from top inner edge of Panel C down to window

# Control Panel (A) hole diameters (centers extracted directly from PDF Page 19)
UTIL_BTN_DIA = 28.6        # Page 19 exact: 28.57 mm (1-1/8" utility buttons)
ACTION_BTN_DIA = 30.0      # Standard 30 mm Sanwa/arcade pushbuttons
JOYSTICK_HOLE_DIA = 25.4   # 1" joystick shaft hole (Page 19 exact: 25.56 mm)
JOYSTICK_RECESS_DEPTH = 0.0  # Optional underside pocket depth (mm) for short-shaft sticks

# Optional built-in cutouts
SPEAKER_GRILLE_ENABLED = True
BACK_VENT_ENABLED = True
```

### Common Tweaks

- **Tighter / Looser Press-Fit**: Change `FIT_CLEARANCE` in `0.03–0.05 mm` steps (`0.12 mm` for tighter press-fit, `0.20 mm` for thicker 2-part epoxy or looser printers). Re-run and print `00_fit_test_coupon.stl` to verify.
- **Cutting Your Monitor Window in Panel C**: Measure your LCD panel's active area (or decased bezel opening), set `SCREEN_CUTOUT_W` and `SCREEN_CUTOUT_H`, and adjust `SCREEN_TOP_MARGIN` so the window centers nicely above the control panel. Re-run to regenerate `15`–`18` cleanly.
- **28.6 mm American-Style Happ Buttons**: Set `ACTION_BTN_DIA = 28.6` if you use classic `1-1/8"` Happ/Suzo pushbuttons instead of `30 mm` Japanese-style snap-in buttons.
- **Short-Shaft Joysticks**: Because the panels are `12.7 mm` (`½"`) thick, short-shaft Sanwa joysticks may feel recessed unless you set `JOYSTICK_RECESS_DEPTH = 4.0` (creates an underside thinning pocket leaving `8.7 mm` thickness over the stick mount).

---

## 2. Regenerating & Running Automated Checks

Run both scripts from the project root (`retro-bartop-arcade/`) using `uv`:

```powershell
uv run generate_arcade_stls.py
uv run verify_stls.py
```

### What `verify_stls.py` Verifies Automatically

1. **Watertight & Manifold**: Confirms all `39` STLs are closed, positive-volume manifolds with strictly `1` connected body per cabinet STL (`4` blocks on `00_fit_test_coupon.stl`).
2. **340 mm Bed Fit**: Asserts every tile bounding box stays `≤ 325.0 mm` in X, Y, and Z and sits flat on `Z = 0.0`.
3. **Tenon & Hole Clearances**: Confirms every blind tenon stays `≥ 15 mm` clear of side-panel split seams (`Z = 210`, `Z = 460`, `Y = 215`) and that all 16 control holes clear the center puzzle tabs and side support ledges.
4. **Updated Visual Previews**: Re-renders all 5 diagnostic PNGs in `preview/`.
