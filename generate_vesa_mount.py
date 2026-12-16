# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "manifold3d>=3.0.0",
#   "trimesh>=4.4.0",
#   "shapely>=2.0.0",
#   "numpy>=1.26.0",
#   "scipy>=1.11.0",
#   "matplotlib>=3.8.0",
#   "pymupdf>=1.24.0",
# ]
# ///
"""
Parametric CAD generator for the Universal Adjustable Dual-VESA (75x75 & 100x100 mm)
Rear Monitor Mount (VM1-VM9) retrofitting cleanly onto Screen Panel C without
reprinting any existing cabinet panels.

Mechanical architecture:
- VM1 / VM2: True mirrored Slotted Risers glued to Panel C at X = +-195..+-219 mm,
  presenting 100% flat inner mating faces at X = +-195.0 mm with support-free rear-entry
  anti-rotation M4 hex-nut slide channels on their outer blade faces.
- VM3 / VM4: Shortened Crossbar Arms (370 mm total, X in [-185, +185]) leaving a clean
  10.0 mm channel on each side to VM1/VM2 for zero collision across all monitor depths.
- VM5: Dual-VESA (75x75 & 100x100 mm) Hub Plate (unchanged).
- VM6 / VM7: Bottom Monitor Support Cradles (unchanged).
- VM8 / VM9: Mirrored 90-deg Gusseted L-Angle Corner Brackets bridging VM3/VM4's
  front-to-back outer slots onto VM1/VM2's sideways depth slots with 45-deg teardrop
  horizontal M4 bores and a 45-deg self-supporting central corner gusset (0% supports).

Every STL prints flat on Z=0 with 0% supports, <= 325 mm, watertight, and debossed codes.
"""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import manifold3d as mf
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

import generate_arcade_stls as base
import generate_ikea_diagrams as ikea

# Register "V" stroke locally so debossed VM1..VM9 labels render the "V" cleanly
# without modifying generate_arcade_stls.py.
base.FONT_STROKES.setdefault("V", [[(0.0, 1.0), (0.30, 0.0), (0.60, 1.0)]])

STL_DIR = Path("stls")
PREVIEW_DIR = Path("preview")
IKEA_DIR = PREVIEW_DIR / "ikea"
DOCS_IMG_DIR = Path("build-guide") / "static" / "img"
MANIFEST_PATH = PREVIEW_DIR / "manifest.json"
VESA_MANIFEST_PATH = PREVIEW_DIR / "vesa_manifest.json"

# Universal VESA mount parameters
RISER_HEIGHT = 110.0
RISER_DEPTH = 118.0  # Covers monitor depth 20..65 mm cleanly & clears Back Panel B + SL/SR cleats
RISER_BEVEL_START_X = 104.0  # Rear corner bevel clears SL/SR back cleats (Y <= 28.7) by >= 3.7 mm
RISER_BEVEL_END_Y = 23.0     # Symmetric bevel leaves 64 mm rear height (10.3 mm wall above/below nut tracks)
RISER_BLADE_T = 12.0
RISER_FOOT_W = 24.0          # 24 x 110 mm glue footprint on Panel C (X in [+-195, +-219])
RISER_INNER_X = 195.0        # Flat inner mating faces of VM1/VM2 at X = +-195.0 mm
RISER_SLOT_Y = [37.0, 73.0]  # 36.0 mm vertical spacing (v = +-18.0 mm)
RISER_SLOT_X_RANGE = (28.0, 111.0)  # 83 mm continuous depth slot (covers MON_DEPTH 20..65 mm -> w_hole 65..110 mm)
NUT_CHANNEL_W = 7.4          # Anti-rotation track for M4 hex nut (7.0 mm nominal AF + 0.4 mm slip)
NUT_CHANNEL_DEPTH = 3.8      # Cut down from Z_print=12.0 (0% supports); leaves 8.2 mm solid blade
NUT_CHANNEL_START_X = 24.0   # Runs from X=24.0 all the way out the open rear edge X=118.0

ARM_HALF_SPAN = 185.0        # Total width 370.0 mm (10.0 mm clearance to VM1/VM2 at +-195.0 mm!)
ARM_HEIGHT = 60.0
ARM_T = 12.0
SPLICE_X = 24.0
SPLICE_Y = 18.0              # 36.0 mm vertical bolt spacing matches risers & corner brackets
ARM_OUTER_SLOT_X = (110.0, 172.0)  # 62 mm width adjustment per side

HUB_SIZE = 132.0
HUB_T = 10.0
VESA_SLOT_TRAVEL = 20.0      # +/- 10 mm vertical fine adjustment

CRADLE_LEN = 54.0
CRADLE_WALL = 12.0
CRADLE_WIDTH = 24.0

# VM8 / VM9 90-degree Gusseted L-Angle Corner Bracket parameters
BRACKET_HEIGHT = 46.0        # v in [-23, +23]: clears VM3/VM4 rear ribs (|v| in [24, 30]) by 1.0 mm!
BRACKET_FLANGE_T = 10.0      # 10.0 mm thick crossbar & riser flanges
BRACKET_X_LEN = 50.0         # Spans |X| in [145.0, 195.0] along crossbar
BRACKET_W_LEN = 36.0         # Extends 36.0 mm rearward from VM3/VM4 rear face (w in [w_bar+12, w_bar+48])
BRACKET_BAR_HOLE_ABS_X = 162.0   # Coaxial with VM3/VM4 outer slot [110, 172] (x_loc=33 from outer edge)
BRACKET_RISER_HOLE_DW = 23.0     # w = w_bar + 12 + 23 = w_bar + 35.0 mm = MON_DEPTH + 45.0 mm
BRACKET_BOLT_Z = [5.0, 41.0]     # Maps to v = -18.0 and v = +18.0 mm (center z=23.0 -> v=0.0)
BRACKET_GUSSET_LEG = 12.0        # 12x12 mm triangular gusset, 45-deg self-supporting bottom ramp
BRACKET_GUSSET_RAMP_Z0 = 10.0    # Bottom apex at Z=10.0, expands at 44.95 deg to Z=18.5
BRACKET_GUSSET_FULL_Z0 = 18.5    # Full 12x12 triangle from Z=18.5 to Z=30.0 (v in [-4.5, +7.0])
BRACKET_GUSSET_Z1 = 30.0         # Leaves >= 11.0 mm radius to every v = +-18.0 mm bolt center

M4_SLOT_W = 4.6
M4_CBORE_W = 9.6
M4_CBORE_DEPTH = 4.5
GLUE_GRID_DEPTH = 0.60

HIGHLIGHT_PURPLE = "#7b2cbf"
STEEL_DARK = "#3b4252"
STEEL_SILVER = "#9aa5b1"
BRASS_GOLD = "#d4a017"


def teardrop_hole_2d(cx: float, cz: float, dia: float = M4_SLOT_W) -> Polygon:
    """
    Create a 2D horizontal-print teardrop bore in the (u, z) plane with +z upward.
    Uses exact 45-deg tangent walls meeting a tiny 0.50 mm flat crown (0% droop, 0% supports).
    """
    r = dia / 2.0
    circ = Point(cx, cz).buffer(r, quad_segs=24)
    dx_t = r * math.sqrt(0.5)
    dz_t = r * math.sqrt(0.5)
    z_apex = cz + r * math.sqrt(2.0)
    z_flat = z_apex - 0.25  # 0.50 mm crown width -> 2.0 mm top wall at z_center=41.0
    dx_flat = max(0.05, z_apex - z_flat)
    roof = Polygon([
        (cx - dx_t, cz + dz_t),
        (cx + dx_t, cz + dz_t),
        (cx + dx_flat, z_flat),
        (cx - dx_flat, z_flat),
    ])
    return unary_union([circ, roof])


def build_riser(is_right: bool) -> mf.Manifold:
    """
    Build VM1 (Left) or VM2 (Right) mirrored slotted monitor riser, flat on Z=0 (0% supports).
    Local bed coords:
      X_bed in [0, 118]: depth rearward from Panel C back face (X_bed=0 glues to Panel C)
      Y_bed in [0, 110]: height along Panel C (Y_bed=55 aligns with v=0)
      Z_bed in [0, 24]:  width outward toward Side Panel SL/SR!
        - Z_bed = 0.0 is the 100% FLAT INNER MATING FACE (X_world = -195 on Left, +195 on Right).
        - Z_bed in [0, 12]: 12 mm slotted blade.
        - Z_bed in [8.2, 12.0]: support-free anti-rotation M4 hex-nut slide channel (open rear entry).
        - Z_bed in [12, 24]: raised front glue foot (24 x 110 mm) + smooth 45-deg buttresses.
    """
    blade_2d = Polygon([
        (0.0, 0.0),
        (RISER_BEVEL_START_X, 0.0),
        (RISER_DEPTH, RISER_BEVEL_END_Y),
        (RISER_DEPTH, RISER_HEIGHT - RISER_BEVEL_END_Y),
        (RISER_BEVEL_START_X, RISER_HEIGHT),
        (0.0, RISER_HEIGHT),
    ])

    # Subtract two elongated M4 depth through-slots
    sx0, sx1 = RISER_SLOT_X_RANGE
    for sy in RISER_SLOT_Y:
        slot = base.stadium_slot(0.5 * (sx0 + sx1), sy, sx1 - sx0 + M4_SLOT_W, M4_SLOT_W, horizontal=True)
        blade_2d = blade_2d.difference(slot)

    solid = base.extrude_polygon(blade_2d, RISER_BLADE_T, z0=0.0)

    # Raised front glue foot (X=0..14, Y=0..110, Z=12..24) -> 24 x 110 mm bonding face!
    foot_2d = box(0.0, 0.0, 14.0, RISER_HEIGHT)
    solid = solid + base.extrude_polygon(foot_2d, RISER_FOOT_W - RISER_BLADE_T + 0.5, z0=RISER_BLADE_T - 0.5)

    # Two smooth 45-degree triangular buttresses (Z=12..24, X slopes 26 -> 14, 0% overhang!)
    for y0, y1 in [(0.0, 14.0), (RISER_HEIGHT - 14.0, RISER_HEIGHT)]:
        pts = [
            [13.5, y0, RISER_BLADE_T - 0.5],
            [26.0, y0, RISER_BLADE_T],
            [13.5, y0, RISER_FOOT_W],
            [14.0, y0, RISER_FOOT_W],
            [13.5, y1, RISER_BLADE_T - 0.5],
            [26.0, y1, RISER_BLADE_T],
            [13.5, y1, RISER_FOOT_W],
            [14.0, y1, RISER_FOOT_W],
        ]
        solid = solid + mf.Manifold.hull_points(pts)

    # Support-free anti-rotation M4 hex-nut slide channels cut down from Z_print=12.0
    # Open rear entry at X = RISER_DEPTH so M4 nuts slide in even AFTER gluing VM1/VM2 to Panel C!
    half_nw = NUT_CHANNEL_W / 2.0
    for sy in RISER_SLOT_Y:
        track_2d = box(NUT_CHANNEL_START_X, sy - half_nw, RISER_DEPTH + 2.0, sy + half_nw)
        track_3d = base.extrude_polygon(track_2d, NUT_CHANNEL_DEPTH + 1.0, z0=RISER_BLADE_T - NUT_CHANNEL_DEPTH)
        solid = solid - track_3d

    # Recessed 0.60 mm glue channels on the X=0 bonding face (inset >= 3 mm from all edges)
    glue_yz = []
    for gy in np.linspace(14.0, RISER_HEIGHT - 14.0, 6):
        glue_yz.append(base.stadium_slot(gy, RISER_FOOT_W * 0.5, 14.0, 3.2, horizontal=False))
    glue_cut_yz = unary_union(glue_yz)
    perm_yzx = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=np.float64)
    glue_3d = base.transform_manifold(base.extrude_polygon(glue_cut_yz, GLUE_GRID_DEPTH + 0.5, z0=-0.5), perm_yzx)
    solid = solid - glue_3d

    # Deboss VM1 / VM2 on Z=12.0 outer flat strip between the two nut tracks (X=66, Y=55)
    # VM2 mounts with Y_bed -> -v_w so angle_deg=180 keeps VM2 upright in the cabinet!
    code = "VM2" if is_right else "VM1"
    angle = 180.0 if is_right else 0.0
    solid = solid - base.make_debossed_label(code, 66.0, 55.0, RISER_BLADE_T, base.LABEL_DEPTH, 11.0, 1.4, angle_deg=angle)
    return solid


def build_crossbar_arms() -> tuple[mf.Manifold, mf.Manifold, mf.Manifold, mf.Manifold]:
    """
    Build shortened VM3 (Left Arm) and VM4 (Right Arm), total span 370 mm (X in [-185, +185]),
    leaving a 10.0 mm clearance channel on each side to VM1/VM2 (+-195.0 mm).
    Split at X=0 with puzzle tab + 4x M4 captive hex nuts at (+-24, +-18).
    """
    bar_2d = box(-ARM_HALF_SPAN, -ARM_HEIGHT / 2.0, ARM_HALF_SPAN, ARM_HEIGHT / 2.0)

    # Outer adjustment slots (|X| in [110, 172], Y = +-18)
    for sx_sign in [-1.0, +1.0]:
        for sy in [-SPLICE_Y, +SPLICE_Y]:
            x0 = sx_sign * ARM_OUTER_SLOT_X[0]
            x1 = sx_sign * ARM_OUTER_SLOT_X[1]
            cx = 0.5 * (x0 + x1)
            length = abs(x1 - x0) + M4_SLOT_W
            bar_2d = bar_2d.difference(base.stadium_slot(cx, sy, length, M4_SLOT_W, horizontal=True))

    # 4 center splice through-holes at (+-24, +-18)
    for sx in [-SPLICE_X, +SPLICE_X]:
        for sy in [-SPLICE_Y, +SPLICE_Y]:
            bar_2d = bar_2d.difference(box(sx - 0.01, sy - 0.01, sx + 0.01, sy + 0.01).buffer(2.25, quad_segs=24))

    bar_3d = base.extrude_polygon(bar_2d, ARM_T, z0=0.0)

    # Raised 4 mm perimeter stiffening ribs on rear face (Z=12..16, |Y| in [24, 30], |X| in [38, 185])
    for sx_sign in [-1.0, +1.0]:
        x_a = 38.0 if sx_sign > 0 else -ARM_HALF_SPAN
        x_b = ARM_HALF_SPAN if sx_sign > 0 else -38.0
        for y_a, y_b in [(-30.0, -24.0), (24.0, 30.0)]:
            rib = base.extrude_polygon(box(x_a, y_a, x_b, y_b), 4.5, z0=ARM_T - 0.5)
            bar_3d = bar_3d + rib

    # Captive M4 hex nut pockets on Z=12.0 rear face at (+-24, +-18)
    for sx in [-SPLICE_X, +SPLICE_X]:
        for sy in [-SPLICE_Y, +SPLICE_Y]:
            nut_poly = base.hex_nut_polygon(sx, sy, base.M4_NUT_AF)
            bar_3d = bar_3d - base.extrude_polygon(nut_poly, base.M4_NUT_DEPTH + 0.5, z0=ARM_T - base.M4_NUT_DEPTH)

    # Split cleanly at X=0 with 1 centered flared puzzle tab (Y=0)
    arm_l, arm_r = base.split_solid_with_puzzle_seam(bar_3d, ARM_T, 0.0, "x", [0.0], base.SMALL_TAB)

    # Deboss VM3 & VM4 on Z=12.0 rear face (X=+-72, Y=0) — clear of splice & VM8/VM9 flanges
    arm_l = arm_l - base.make_debossed_label("VM3", -72.0, 0.0, ARM_T, base.LABEL_DEPTH, 13.0, 1.5)
    arm_r = arm_r - base.make_debossed_label("VM4", +72.0, 0.0, ARM_T, base.LABEL_DEPTH, 13.0, 1.5)

    # Translate each arm cleanly to [0..dx, 0..dy, 0..dz] on build bed
    b_l = arm_l.bounding_box()
    arm_l_bed = arm_l.translate([-b_l[0], -b_l[1], -b_l[2]])
    b_r = arm_r.bounding_box()
    arm_r_bed = arm_r.translate([-b_r[0], -b_r[1], -b_r[2]])
    return arm_l_bed, arm_r_bed, arm_l, arm_r


def build_hub_plate() -> tuple[mf.Manifold, mf.Manifold]:
    """
    Build VM5 Universal Dual-VESA (75x75 & 100x100 mm) Hub Plate (unchanged).
    Z_print=0 touches the monitor back (45-deg countersunk M4 splice holes);
    Z_print=10 touches VM3/VM4 (recessed 4.5 mm VESA counterbore slots + VM5/75/100 labels).
    """
    half = HUB_SIZE / 2.0
    c = 6.0
    plate_2d = Polygon([
        (-half + c, -half), (half - c, -half),
        (half, -half + c), (half, half - c),
        (half - c, half), (-half + c, half),
        (-half, half - c), (-half, -half + c),
    ])

    cbore_slots = []
    for v_half in [37.5, 50.0]:
        for sx in [-v_half, +v_half]:
            for sy in [-v_half, +v_half]:
                through = base.stadium_slot(sx, sy, VESA_SLOT_TRAVEL + M4_SLOT_W, M4_SLOT_W, horizontal=False)
                plate_2d = plate_2d.difference(through)
                cbore_slots.append(base.stadium_slot(sx, sy, VESA_SLOT_TRAVEL + M4_CBORE_W, M4_CBORE_W, horizontal=False))

    for sx in [-SPLICE_X, +SPLICE_X]:
        for sy in [-SPLICE_Y, +SPLICE_Y]:
            plate_2d = plate_2d.difference(box(sx - 0.01, sy - 0.01, sx + 0.01, sy + 0.01).buffer(2.25, quad_segs=24))

    hub = base.extrude_polygon(plate_2d, HUB_T, z0=0.0)
    hub = hub - base.extrude_polygon(unary_union(cbore_slots), M4_CBORE_DEPTH + 0.5, z0=HUB_T - M4_CBORE_DEPTH)

    for sx in [-SPLICE_X, +SPLICE_X]:
        for sy in [-SPLICE_Y, +SPLICE_Y]:
            csink = mf.Manifold.cylinder(2.7, 4.85, 2.15, circular_segments=32).translate([sx, sy, -0.1])
            hub = hub - csink

    hub = hub - base.make_debossed_label("VM5", 0.0, 0.0, HUB_T, base.LABEL_DEPTH, 12.0, 1.5)
    hub = hub - base.make_debossed_label("75", 0.0, 37.5, HUB_T, base.LABEL_DEPTH, 7.5, 1.1)
    hub = hub - base.make_debossed_label("100", 0.0, -53.0, HUB_T, base.LABEL_DEPTH, 7.5, 1.1)

    b = hub.bounding_box()
    hub_bed = hub.translate([-b[0], -b[1], -b[2]])
    return hub_bed, hub


def build_support_cradle(code: str) -> mf.Manifold:
    """
    Build VM6 / VM7 bottom monitor support cradle, flat on Z=0 (0% supports, unchanged).
    X=0 glues to Panel C, Y=0..12 bottom shelf supports monitor bottom edge, lip at X=48..54.
    """
    l_2d = Polygon([
        (0.0, 0.0),
        (CRADLE_LEN, 0.0),
        (CRADLE_LEN, CRADLE_WALL + 4.0),
        (CRADLE_LEN - 6.0, CRADLE_WALL + 4.0),
        (CRADLE_LEN - 6.0, CRADLE_WALL),
        (CRADLE_WALL, CRADLE_WALL),
        (CRADLE_WALL, CRADLE_LEN),
        (0.0, CRADLE_LEN),
    ])
    solid = base.extrude_polygon(l_2d, CRADLE_WIDTH, z0=0.0)

    gusset_2d = Polygon([
        (CRADLE_WALL - 0.5, CRADLE_WALL - 0.5),
        (CRADLE_WALL + 20.0, CRADLE_WALL - 0.5),
        (CRADLE_WALL - 0.5, CRADLE_WALL + 20.0),
    ])
    solid = solid + base.extrude_polygon(gusset_2d, 12.0, z0=0.0)

    g_yz = base.stadium_slot(CRADLE_LEN * 0.52, CRADLE_WIDTH * 0.5, 22.0, 4.0, horizontal=False)
    perm_yzx = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=np.float64)
    solid = solid - base.transform_manifold(base.extrude_polygon(g_yz, GLUE_GRID_DEPTH + 0.5, z0=-0.5), perm_yzx)

    solid = solid - base.make_debossed_label(code, CRADLE_WALL * 0.5, 34.0, CRADLE_WIDTH, base.LABEL_DEPTH, 7.2, 1.1, angle_deg=90.0)
    return solid


def build_corner_bracket(is_right: bool) -> mf.Manifold:
    """
    Build VM8 (Left) or VM9 (Right) 90-degree Gusseted L-Angle Corner Bracket, flat on Z=0 (0% supports).
    Bed frame (X_print in [0, 50], Y_print in [0, 36], Z_print in [0, 46]):
      - Maps to cabinet via (+u, -w, +v):
        * Z_print = 0..46 maps to v in [-23, +23] (1.0 mm clear of VM3/VM4 rear ribs at |v| in [24, 30]).
        * Y_print = 36 maps to w = w_bar + 12 (flat mating face against VM3/VM4 rear face).
        * Y_print = 0 maps to w = w_bar + 48 (rear edge of riser flange).
        * For VM8 (Left):  X_print=0 maps to X_world=-195 (flat mating face against VM1 inner face),
                           X_print=50 maps to X_world=-145.
        * For VM9 (Right): X_print=50 maps to X_world=+195 (flat mating face against VM2 inner face),
                           X_print=0 maps to X_world=+145.
      - Crossbar flange (10 mm thick): 2x M4 teardrop-roof through-holes at |X_world|=162, v=+-18.
      - Riser flange (10 mm thick):    2x M4 teardrop-roof through-holes at w=w_bar+35 (Y_print=13), v=+-18.
      - Central 45-deg triangular gusset: 12x12 mm corner web with 44.95-deg self-supporting underside ramp
        (Z_print=10.0..18.5) + full web (Z_print=18.5..30.0), leaving >= 11.0 mm radial clearance to every bolt.
      - Debossed VM8 / VM9 code on the Z_print=46.0 top face (faces UP in cabinet!).
    """
    t = BRACKET_FLANGE_T   # 10.0 mm
    lx = BRACKET_X_LEN     # 50.0 mm
    ly = BRACKET_W_LEN     # 36.0 mm
    h = BRACKET_HEIGHT     # 46.0 mm
    ch = 2.0               # small chamfer on free outer tips only

    # Build L-profile in bed XY (VM8: riser flange on left X in [0, 10], crossbar flange at top Y in [26, 36])
    if not is_right:
        l_pts = [
            (0.0, 0.0),
            (t - ch, 0.0),
            (t, ch),
            (t, ly - t),
            (lx - ch, ly - t),
            (lx, ly - t + ch),
            (lx, ly),
            (0.0, ly),
        ]
        corner_x, corner_y = t, ly - t
        bar_hole_x = RISER_INNER_X - BRACKET_BAR_HOLE_ABS_X  # 195 - 162 = 33.0
        gusset_x_far = t + BRACKET_GUSSET_LEG                # 22.0
        gusset_x_in = t - 0.5
        label_x = 15.0
        code = "VM8"
    else:
        # True mirror across X = lx/2: riser flange on right X in [40, 50], crossbar flange at top Y in [26, 36]
        l_pts = [
            (lx, 0.0),
            (lx, ly),
            (0.0, ly),
            (0.0, ly - t + ch),
            (ch, ly - t),
            (lx - t, ly - t),
            (lx - t, ch),
            (lx - t + ch, 0.0),
        ]
        corner_x, corner_y = lx - t, ly - t
        bar_hole_x = lx - (RISER_INNER_X - BRACKET_BAR_HOLE_ABS_X)  # 50 - 33 = 17.0
        gusset_x_far = (lx - t) - BRACKET_GUSSET_LEG                # 28.0
        gusset_x_in = (lx - t) + 0.5
        label_x = 35.0
        code = "VM9"

    solid = base.extrude_polygon(Polygon(l_pts), h, z0=0.0)

    # Central 45-degree triangular corner gusset with smooth 44.95-deg self-supporting bottom ramp (0% supports!)
    gusset_y_in = (ly - t) + 0.5
    gusset_y_far = (ly - t) - BRACKET_GUSSET_LEG  # 26 - 12 = 14.0
    ramp_z0 = BRACKET_GUSSET_RAMP_Z0              # 10.0
    full_z0 = BRACKET_GUSSET_FULL_Z0              # 18.5
    full_z1 = BRACKET_GUSSET_Z1                   # 30.0

    # Bottom 45-deg pyramidal ramp (hull of inner-corner apex at Z=10.0 to full 12x12 triangle at Z=18.5)
    ramp_pts = [
        [gusset_x_in, gusset_y_in, ramp_z0],
        [corner_x, corner_y, ramp_z0],
        [gusset_x_in, gusset_y_in, full_z0],
        [gusset_x_far, gusset_y_in, full_z0],
        [gusset_x_in, gusset_y_far, full_z0],
    ]
    gusset_ramp = mf.Manifold.hull_points(ramp_pts)

    # Full 12x12 triangular web from Z=18.5 to Z=30.0 (overlap -0.1 mm with ramp for watertight union)
    tri_poly = Polygon([
        (gusset_x_in, gusset_y_in),
        (gusset_x_far, gusset_y_in),
        (gusset_x_in, gusset_y_far),
    ])
    gusset_top = base.extrude_polygon(tri_poly, full_z1 - (full_z0 - 0.1), z0=full_z0 - 0.1)
    solid = solid + gusset_ramp + gusset_top

    # Subtract 2x M4 teardrop-roof through-holes in CROSSBAR FLANGE (along Y_print, through Y in [26, 36])
    # Map 2D (X, Z) extruded along +H -> (X, Y, Z) with H -> Y
    perm_xzy = np.array([
        [1, 0, 0, 0],
        [0, 0, 1, 0],
        [0, 1, 0, 0],
        [0, 0, 0, 1],
    ], dtype=np.float64)
    # Note det(perm_xzy) = -1 -> flip X->X, Z->Z, H->-Y? Use det=+1: (u, v, w) -> (u, -w, v)!
    mat_bar_hole = np.array([
        [1, 0, 0, 0],
        [0, 0, -1, ly + 1.0],
        [0, 1, 0, 0],
        [0, 0, 0, 1],
    ], dtype=np.float64)
    assert abs(np.linalg.det(mat_bar_hole[:3, :3]) - 1.0) < 1e-6
    for bz in BRACKET_BOLT_Z:
        td = teardrop_hole_2d(bar_hole_x, bz, M4_SLOT_W)
        cutter = base.transform_manifold(base.extrude_polygon(td, t + 2.0, z0=0.0), mat_bar_hole)
        solid = solid - cutter

    # Subtract 2x M4 teardrop-roof through-holes in RISER FLANGE (along X_print, at Y_print = 13.0)
    # Map 2D (Y, Z) extruded along +H -> (X, Y, Z) with det=+1: (u, v, w) -> (w, u, v)
    riser_hole_y = ly - t - BRACKET_RISER_HOLE_DW + t  # Wait: w = w_bar+12+(ly-y) => ly-y = 23 => y = 36-23 = 13.0!
    riser_hole_y = ly - BRACKET_RISER_HOLE_DW  # 36.0 - 23.0 = 13.0 mm -> w = w_bar + 35.0 mm!
    x_start = -1.0 if not is_right else (lx - t - 1.0)
    mat_riser_hole = np.array([
        [0, 0, 1, x_start],
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, 0, 1],
    ], dtype=np.float64)
    assert abs(np.linalg.det(mat_riser_hole[:3, :3]) - 1.0) < 1e-6
    for bz in BRACKET_BOLT_Z:
        td = teardrop_hole_2d(riser_hole_y, bz, M4_SLOT_W)
        cutter = base.transform_manifold(base.extrude_polygon(td, t + 2.0, z0=0.0), mat_riser_hole)
        solid = solid - cutter

    # Deboss VM8 / VM9 on Z_print=46.0 top face (over solid corner, clear of bolt holes!)
    solid = solid - base.make_debossed_label(code, label_x, ly - t / 2.0, h, base.LABEL_DEPTH, 5.6, 0.95)
    return solid


def make_m4_bolt_mesh(length_mm: float = 30.0) -> trimesh.Trimesh:
    """Create a crisp 3D M4 socket-head cap screw along +Z (head at Z in [-4, 0], shank Z in [0, length])."""
    head = mf.Manifold.cylinder(4.0, 3.5, 3.5, circular_segments=24).translate([0.0, 0.0, -4.0])
    hex_sock = base.extrude_polygon(base.hex_nut_polygon(0.0, 0.0, 2.6), 2.2, z0=-4.2)
    head = head - hex_sock
    shank = mf.Manifold.cylinder(length_mm, 2.0, 2.0, circular_segments=24)
    return base.manifold_to_trimesh(head + shank)


def make_m4_washer_mesh() -> trimesh.Trimesh:
    """Create an M4 flat washer (OD 9.0 mm, ID 4.3 mm, T 0.8 mm) along Z in [0, 0.8]."""
    ring = Point(0, 0).buffer(4.5, quad_segs=24).difference(Point(0, 0).buffer(2.15, quad_segs=24))
    return base.manifold_to_trimesh(base.extrude_polygon(ring, 0.8, z0=0.0))


def make_m4_nut_mesh() -> trimesh.Trimesh:
    """Create an M4 hex nut (AF 7.0 mm, ID 3.4 mm, T 3.2 mm) along Z in [0, 3.2]."""
    nut_2d = base.hex_nut_polygon(0.0, 0.0, 7.0).difference(Point(0, 0).buffer(1.7, quad_segs=20))
    return base.manifold_to_trimesh(base.extrude_polygon(nut_2d, 3.2, z0=0.0))


def trimesh_to_manifold(tm: trimesh.Trimesh) -> mf.Manifold:
    """Convert a watertight Trimesh to a Manifold for exact boolean intersection tests."""
    m_mesh = mf.Mesh(
        vert_properties=np.asarray(tm.vertices, dtype=np.float32),
        tri_verts=np.asarray(tm.faces, dtype=np.uint32),
    )
    return mf.Manifold(m_mesh)


def check_plate_clearances(placed_parts: list[tuple[str, mf.Manifold]], min_gap_mm: float = 5.0) -> float:
    """Verify every pair of parts on the full-kit plate has >= min_gap_mm XY clearance."""
    bboxes = [(name, solid.bounding_box()) for name, solid in placed_parts]
    min_found = 1e9
    for i in range(len(bboxes)):
        n1, b1 = bboxes[i]
        for j in range(i + 1, len(bboxes)):
            n2, b2 = bboxes[j]
            dx = max(0.0, b1[0] - b2[3], b2[0] - b1[3])
            dy = max(0.0, b1[1] - b2[4], b2[1] - b1[4])
            gap = math.hypot(dx, dy)
            min_found = min(min_found, gap)
            assert gap >= min_gap_mm - 1e-6, f"Plate clearance too tight between {n1} and {n2}: {gap:.2f} mm < {min_gap_mm} mm"
    return min_found


def main() -> None:
    base.set_circular_segments(48)
    STL_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    IKEA_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_IMG_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Build all 9 VESA parts (VM1-VM9)
    vm1_bed = build_riser(is_right=False)
    vm2_bed = build_riser(is_right=True)
    vm3_bed, vm4_bed, vm3_centered, vm4_centered = build_crossbar_arms()
    vm5_bed, vm5_centered = build_hub_plate()
    vm6_bed = build_support_cradle("VM6")
    vm7_bed = build_support_cradle("VM7")
    vm8_bed = build_corner_bracket(is_right=False)
    vm9_bed = build_corner_bracket(is_right=True)

    parts = [
        ("39_vesa_riser_left", "VM1", vm1_bed, "Mirrored Slotted Riser Left (20-65 mm depth, anti-rotation M4 nut tracks)"),
        ("40_vesa_riser_right", "VM2", vm2_bed, "Mirrored Slotted Riser Right (20-65 mm depth, anti-rotation M4 nut tracks)"),
        ("41_vesa_bar_left", "VM3", vm3_bed, "Shortened Crossbar Left Arm (370 mm span, M4 splice + outer slot)"),
        ("42_vesa_bar_right", "VM4", vm4_bed, "Shortened Crossbar Right Arm (370 mm span, M4 splice + outer slot)"),
        ("43_vesa_hub_plate", "VM5", vm5_bed, "Dual-VESA 75x75 & 100x100 Hub Plate"),
        ("44_vesa_support_clip_left", "VM6", vm6_bed, "Bottom Monitor Support Cradle Left"),
        ("45_vesa_support_clip_right", "VM7", vm7_bed, "Bottom Monitor Support Cradle Right"),
        ("47_vesa_corner_bracket_left", "VM8", vm8_bed, "90-deg Gusseted L-Angle Corner Bracket Left (teardrop M4 bores)"),
        ("48_vesa_corner_bracket_right", "VM9", vm9_bed, "90-deg Gusseted L-Angle Corner Bracket Right (teardrop M4 bores)"),
    ]

    vesa_records = []
    print(f"{'Code':<7} {'STL Name':<34} {'Dims (X x Y x Z mm)':<24} {'Vol(cm3)':>8} {'Watertight':>10} {'Parts':>6}")
    print("-" * 97)

    for name, code, solid, desc in parts:
        bb = solid.bounding_box()
        if abs(bb[2]) > 0.02:
            raise RuntimeError(f"{name} does not sit flat on Z=0: min_z={bb[2]:.4f}")
        out_path = STL_DIR / f"{name}.stl"
        tm = base.manifold_to_trimesh(solid)
        tm.export(str(out_path))
        tm_chk = trimesh.load_mesh(str(out_path))
        dims = tm_chk.bounds[1] - tm_chk.bounds[0]
        n_comps = len(tm_chk.split(only_watertight=False))
        wt = bool(tm_chk.is_watertight and tm_chk.is_volume and tm_chk.volume > 0.0)
        vol_cm3 = float(tm_chk.volume / 1000.0)
        assert wt and n_comps == 1 and all(d <= base.MAX_TILE_MM for d in dims), (
            f"Check failed on {name}: wt={wt}, comps={n_comps}, dims={dims}"
        )
        print(f"{code:<7} {name:<34} {dims[0]:6.1f} x {dims[1]:6.1f} x {dims[2]:5.1f}  {vol_cm3:8.1f} {str(wt):>10} {n_comps:>6}")
        vesa_records.append({
            "code": code,
            "name": name,
            "stl_path": str(out_path).replace("\\", "/"),
            "dims_mm": [round(float(d), 2) for d in dims],
            "volume_cm3": round(vol_cm3, 2),
            "desc": desc,
        })

    # 2. Pack ALL 9 parts (VM1-VM9) onto ONE single <= 325.0 x 325.0 mm plate with >= 8 mm clearance!
    vm3_rot = vm3_bed.rotate([0, 0, 90])
    b3r = vm3_rot.bounding_box()
    vm3_rot = vm3_rot.translate([-b3r[0], -b3r[1], -b3r[2]])

    vm4_rot = vm4_bed.rotate([0, 0, 90])
    b4r = vm4_rot.bounding_box()
    vm4_rot = vm4_rot.translate([-b4r[0], -b4r[1], -b4r[2]])

    placed_plate = [
        ("VM1", vm1_bed.translate([0.0, 0.0, 0.0])),        # X: 0..118,   Y: 0..110
        ("VM2", vm2_bed.translate([126.0, 0.0, 0.0])),      # X: 126..244, Y: 0..110
        ("VM6", vm6_bed.translate([254.0, 0.0, 0.0])),      # X: 254..308, Y: 0..54
        ("VM7", vm7_bed.translate([254.0, 62.0, 0.0])),     # X: 254..308, Y: 62..116
        ("VM5", vm5_bed.translate([0.0, 122.0, 0.0])),      # X: 0..132,   Y: 122..254
        ("VM8", vm8_bed.translate([0.0, 264.0, 0.0])),      # X: 0..50,    Y: 264..300
        ("VM9", vm9_bed.translate([60.0, 264.0, 0.0])),     # X: 60..110,  Y: 264..300
        ("VM3", vm3_rot.translate([144.0, 122.0, 0.0])),    # X: 144..204, Y: 122..317
        ("VM4", vm4_rot.translate([214.0, 126.0, 0.0])),    # X: 214..274, Y: 126..311
    ]
    min_plate_gap = check_plate_clearances(placed_plate, min_gap_mm=5.0)
    kit_plate = placed_plate[0][1]
    for _, s in placed_plate[1:]:
        kit_plate = kit_plate + s

    kit_bb = kit_plate.bounding_box()
    assert abs(kit_bb[2]) <= 0.02, f"Kit plate does not sit flat on Z=0: min_z={kit_bb[2]:.4f}"
    kit_path = STL_DIR / "46_vesa_mount_full_kit_plate.stl"
    base.manifold_to_trimesh(kit_plate).export(str(kit_path))
    tm_kit = trimesh.load_mesh(str(kit_path))
    k_dims = tm_kit.bounds[1] - tm_kit.bounds[0]
    k_comps = len(tm_kit.split(only_watertight=False))
    k_wt = bool(tm_kit.is_watertight and tm_kit.is_volume and tm_kit.volume > 0.0)
    k_vol = float(tm_kit.volume / 1000.0)
    assert k_wt and k_comps == 9 and all(d <= base.MAX_TILE_MM for d in k_dims), (
        f"Kit plate check failed: dims={k_dims}, wt={k_wt}, comps={k_comps}"
    )
    print(f"{'VM1-9':<7} {'46_vesa_mount_full_kit_plate':<34} {k_dims[0]:6.1f} x {k_dims[1]:6.1f} x {k_dims[2]:5.1f}  {k_vol:8.1f} {str(k_wt):>10} {k_comps:>6}")
    print(f"Kit plate verified: 9 watertight parts, min part-to-part gap = {min_plate_gap:.1f} mm (>= 5.0 mm)")

    # 3. Position assembled VESA mount behind Screen Panel C in cabinet world space
    cab_manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    by_code = ikea.load_tile_meshes(cab_manifest)
    c_meshes = [by_code[c]["world"] for c in ["C1", "C2", "C3", "C4"]]
    c_union = trimesh.util.concatenate(c_meshes)

    mat_c1 = np.array(by_code["C1"]["meta"]["mat_l2w"], dtype=np.float64)
    u_w = np.array([1.0, 0.0, 0.0])
    v_w = mat_c1[:3, 1]
    w_w = mat_c1[:3, 2]
    c_bounds = c_union.bounds
    c_center_w = 0.5 * (c_bounds[0] + c_bounds[1])
    c_back_pt = mat_c1[:3, 3] + w_w * 12.7
    c_mid_back = np.array([0.0, c_center_w[1], c_center_w[2]])
    d_plane = np.dot(c_mid_back - c_back_pt, w_w)
    p_hub_screen = c_mid_back - w_w * d_plane + v_w * 10.0

    mat_c_back = base.make_rigid_frame(p_hub_screen, u_w, v_w, w_w)

    MON_W = 365.0
    MON_H = 290.0

    def assemble_at_depth(mon_depth: float) -> dict[str, mf.Manifold]:
        """Return world-space Manifold solids for VM1-VM9 + representative monitor at `mon_depth`."""
        mon_local = base.extrude_polygon(box(-MON_W / 2, -MON_H / 2, MON_W / 2, MON_H / 2), mon_depth, z0=0.0)
        mon_m = base.transform_manifold(mon_local, mat_c_back)

        # VM5 Hub: w in [mon_depth, mon_depth + 10]
        mat_hub_w = mat_c_back @ trimesh.transformations.translation_matrix([0.0, 0.0, mon_depth])
        vm5_m = base.transform_manifold(vm5_centered, mat_hub_w)

        # VM3 & VM4 Crossbar: w in [mon_depth + 10, mon_depth + 22] (ribs to +26 at |v| in [24, 30])
        w_bar = mon_depth + HUB_T
        mat_bar_w = mat_c_back @ trimesh.transformations.translation_matrix([0.0, 0.0, w_bar])
        vm3_m = base.transform_manifold(vm3_centered, mat_bar_w)
        vm4_m = base.transform_manifold(vm4_centered, mat_bar_w)

        # VM1 (Left) & VM2 (Right) Mirrored Risers:
        # Flat inner face Z_bed=0 at X = +-195.0, glue foot Z_bed=0..24 outward to X = +-219.0!
        p0_vm1 = p_hub_screen + np.array([-RISER_INNER_X, 0.0, 0.0]) - v_w * (RISER_HEIGHT / 2.0)
        mat_vm1 = base.make_rigid_frame(p0_vm1, w_w, v_w, -u_w)
        vm1_m = base.transform_manifold(vm1_bed, mat_vm1)

        p0_vm2 = p_hub_screen + np.array([+RISER_INNER_X, 0.0, 0.0]) + v_w * (RISER_HEIGHT / 2.0)
        mat_vm2 = base.make_rigid_frame(p0_vm2, w_w, -v_w, u_w)
        vm2_m = base.transform_manifold(vm2_bed, mat_vm2)

        # VM6 & VM7 Bottom Support Cradles (Y_bed=0 flat shelf supports monitor bottom at v=-MON_H/2;
        # vertical glue leg & 45-deg gusset extend downward below monitor along -v_w — zero collision!)
        def cradle_manifold(x_pos: float, solid_cradle: mf.Manifold) -> mf.Manifold:
            p0 = p_hub_screen + np.array([x_pos - CRADLE_WIDTH / 2.0, 0.0, 0.0]) + v_w * (-MON_H / 2.0)
            mat_cr = base.make_rigid_frame(p0, w_w, -v_w, u_w)
            return base.transform_manifold(solid_cradle, mat_cr)

        vm6_m = cradle_manifold(-110.0, vm6_bed)
        vm7_m = cradle_manifold(+110.0, vm7_bed)

        # VM8 (Left) & VM9 (Right) 90-deg L-Angle Corner Brackets:
        # Bed (X, Y, Z) -> (+u, -w, +v), with Y=36 at w=w_bar+12 and Z=0 at v=-23
        w_bracket_rear = w_bar + ARM_T + BRACKET_W_LEN  # w_bar + 48.0
        p0_vm8 = p_hub_screen + np.array([-RISER_INNER_X, 0.0, 0.0]) - v_w * (BRACKET_HEIGHT / 2.0) + w_w * w_bracket_rear
        mat_vm8 = base.make_rigid_frame(p0_vm8, u_w, -w_w, v_w)
        vm8_m = base.transform_manifold(vm8_bed, mat_vm8)

        p0_vm9 = p_hub_screen + np.array([RISER_INNER_X - BRACKET_X_LEN, 0.0, 0.0]) - v_w * (BRACKET_HEIGHT / 2.0) + w_w * w_bracket_rear
        mat_vm9 = base.make_rigid_frame(p0_vm9, u_w, -w_w, v_w)
        vm9_m = base.transform_manifold(vm9_bed, mat_vm9)

        return {
            "VM1": vm1_m, "VM2": vm2_m, "VM3": vm3_m, "VM4": vm4_m,
            "VM5": vm5_m, "VM6": vm6_m, "VM7": vm7_m, "VM8": vm8_m, "VM9": vm9_m,
            "MON": mon_m,
        }

    # 4. Programmatic Geometry, Collision & Coaxial Bolt Alignment Assertions!
    # Load cabinet side panels (including cleats!) and Back Panel B for exact 3D interference verification
    cab_check_solids = {
        "SL": [trimesh_to_manifold(by_code[c]["world"]) for c in ["SL1", "SL2", "SL3", "SL4"]],
        "SR": [trimesh_to_manifold(by_code[c]["world"]) for c in ["SR1", "SR2", "SR3", "SR4"]],
        "B":  [trimesh_to_manifold(by_code[c]["world"]) for c in ["B1", "B2", "B3", "B4"]],
    }

    # Verify gusset radial clearance >= 11.0 mm to all 4 bolt centers on VM8/VM9
    for bz in BRACKET_BOLT_Z:
        # Crossbar bolt at (33, 26, bz) vs gusset (X <= 22, Z in [10, 30])
        d_bar = math.hypot(33.0 - 22.0, max(0.0, BRACKET_GUSSET_RAMP_Z0 - bz, bz - BRACKET_GUSSET_Z1))
        assert d_bar >= 11.0, f"Crossbar bolt clearance to gusset too small: {d_bar:.2f} mm"
        # Riser bolt at (10, 13, bz) vs gusset ramp segment (10, 26 - 12*t, 10 + 8.5*t) and top (10, 14, 30)
        d_riser_top = math.hypot(14.0 - 13.0, abs(bz - BRACKET_GUSSET_Z1))
        ts = np.linspace(0.0, 1.0, 200)
        ys = 26.0 - BRACKET_GUSSET_LEG * ts
        zs = BRACKET_GUSSET_RAMP_Z0 + (BRACKET_GUSSET_FULL_Z0 - BRACKET_GUSSET_RAMP_Z0) * ts
        d_riser_ramp = float(np.min(np.hypot(ys - 13.0, zs - bz)))
        d_riser = min(d_riser_top, d_riser_ramp)
        assert d_riser >= 11.0, f"Riser bolt clearance to gusset too small at z={bz}: {d_riser:.2f} mm"

    depth_test_summary = {}
    for test_depth in [20.0, 35.0, 65.0]:
        solids_d = assemble_at_depth(test_depth)

        # 4a. Zero 3D solid intersection between EVERY pair of (VM1..VM9, MON)
        keys = ["VM1", "VM2", "VM3", "VM4", "VM5", "VM6", "VM7", "VM8", "VM9", "MON"]
        max_inter = 0.0
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                k1, k2 = keys[i], keys[j]
                inter_v = float((solids_d[k1] ^ solids_d[k2]).volume())
                max_inter = max(max_inter, inter_v)
                assert inter_v < 1e-3, f"3D COLLISION at MON_DEPTH={test_depth}: {k1} vs {k2} = {inter_v:.4f} mm^3"

        # 4b. Verify cabinet bounds & zero 3D collision against SL (incl. cleats), SR, and Back Panel B
        vm_only = [solids_d[k] for k in ["VM1", "VM2", "VM3", "VM4", "VM5", "VM6", "VM7", "VM8", "VM9"]]
        all_bbs = np.array([s.bounding_box() for s in vm_only])
        min_x, max_x = float(all_bbs[:, 0].min()), float(all_bbs[:, 3].max())
        min_y, max_y = float(all_bbs[:, 1].min()), float(all_bbs[:, 4].max())
        assert min_x >= -220.6 and max_x <= 220.6, f"Exceeds cabinet cavity at depth={test_depth}: X=[{min_x:.2f}, {max_x:.2f}]"
        assert min_y >= 14.0, f"Clips Back Panel B (Y=12.7) at depth={test_depth}: min_Y={min_y:.2f}"

        for k in ["VM1", "VM2", "VM3", "VM4", "VM5", "VM6", "VM7", "VM8", "VM9"]:
            for cab_name, tile_list in cab_check_solids.items():
                for tile_m in tile_list:
                    iv = float((solids_d[k] ^ tile_m).volume())
                    assert iv < 1e-3, f"Cabinet collision at depth={test_depth}: {k} vs {cab_name} = {iv:.4f} mm^3"

        # 4c. Verify coaxial M4x30 bolt pass-through (zero interference with parts, monitor, or SL/SR!)
        w_bar = test_depth + HUB_T
        w_riser_bolt = w_bar + ARM_T + BRACKET_RISER_HOLE_DW  # test_depth + 45.0
        assert RISER_SLOT_X_RANGE[0] <= w_riser_bolt <= RISER_SLOT_X_RANGE[1], (
            f"Riser bolt w={w_riser_bolt} outside VM1/VM2 slot {RISER_SLOT_X_RANGE}"
        )
        assert ARM_OUTER_SLOT_X[0] <= BRACKET_BAR_HOLE_ABS_X <= ARM_OUTER_SLOT_X[1], (
            f"Crossbar bolt |X|={BRACKET_BAR_HOLE_ABS_X} outside VM3/VM4 slot {ARM_OUTER_SLOT_X}"
        )

        # Test actual 3D M4 (4.0 mm dia x 30 mm long) bolt cylinders for ALL 8 corner bolts!
        for side_sign, r_key, b_key, arm_key in [(-1.0, "VM1", "VM8", "VM3"), (+1.0, "VM2", "VM9", "VM4")]:
            for v_bolt in [-SPLICE_Y, +SPLICE_Y]:
                # Riser bolt: inserted from open inside (|X| = 184.2) outward by 30.0 mm -> |X_tip| = 214.2 mm!
                # Verify bolt shaft (dia 4.0 mm) passes through VM8/VM9 riser hole + VM1/VM2 depth slot with 0 collision
                shaft_x_start = side_sign * (RISER_INNER_X - BRACKET_FLANGE_T - 0.8)  # +-184.2 mm
                shaft_x_tip = side_sign * (RISER_INNER_X - BRACKET_FLANGE_T - 0.8 + 30.0)  # +-214.2 mm
                assert abs(shaft_x_tip) <= 220.6625 - 6.0, f"Riser M4x30 bolt tip too close to Side Panel: {shaft_x_tip:.2f}"
                p_start_r = p_hub_screen + u_w * shaft_x_start + v_w * v_bolt + w_w * w_riser_bolt
                ax_dir = u_w * side_sign
                mat_rb = base.make_rigid_frame(p_start_r, v_w, w_w * side_sign, ax_dir)
                bolt_r_m = base.transform_manifold(mf.Manifold.cylinder(30.0, 2.0, 2.0, circular_segments=24), mat_rb)
                for chk_k in [r_key, b_key, arm_key]:
                    iv = float((bolt_r_m ^ solids_d[chk_k]).volume())
                    assert iv < 1e-3, f"Riser bolt collides with {chk_k} at depth={test_depth}: {iv:.4f} mm^3"
                for tile_m in cab_check_solids["SL" if side_sign < 0 else "SR"]:
                    iv = float((bolt_r_m ^ tile_m).volume())
                    assert iv < 1e-3, f"Riser bolt collides with side panel at depth={test_depth}: {iv:.4f} mm^3"

                # Crossbar bolt: inserted front-to-back along +w from w = w_bar - 0.8 (washer) -> w_bar + 29.2
                # Bolt head (4.0 mm) sits at w in [w_bar - 4.8, w_bar - 0.8] -> clears monitor back (w_bar - 10) by 5.2 mm!
                p_start_c = p_hub_screen + u_w * (side_sign * BRACKET_BAR_HOLE_ABS_X) + v_w * v_bolt + w_w * (w_bar - 0.8)
                mat_cb = base.make_rigid_frame(p_start_c, u_w, v_w, w_w)
                bolt_c_m = base.transform_manifold(mf.Manifold.cylinder(30.0, 2.0, 2.0, circular_segments=24), mat_cb)
                for chk_k in [arm_key, b_key, "MON"]:
                    iv = float((bolt_c_m ^ solids_d[chk_k]).volume())
                    assert iv < 1e-3, f"Crossbar bolt collides with {chk_k} at depth={test_depth}: {iv:.4f} mm^3"

        depth_test_summary[str(int(test_depth))] = {
            "w_riser_bolt_mm": round(w_riser_bolt, 2),
            "min_Y_mm": round(min_y, 2),
            "clearance_to_back_panel_B_mm": round(min_y - 12.7, 2),
            "max_pair_intersection_mm3": round(max_inter, 6),
        }
        print(
            f"Depth {test_depth:4.1f} mm PASS: w_bolt={w_riser_bolt:5.1f} mm, "
            f"X=[{min_x:.1f}, {max_x:.1f}], min_Y={min_y:.1f} mm (+{min_y - 12.7:.1f} mm from Back B), "
            f"max_intersect={max_inter:.6f} mm^3"
        )

    # Export representative 35 mm depth assembled preview STL
    MON_DEPTH = 35.0
    solids_35 = assemble_at_depth(MON_DEPTH)
    mon_world = base.manifold_to_trimesh(solids_35["MON"])
    vm_meshes_35 = {k: base.manifold_to_trimesh(solids_35[k]) for k in ["VM1", "VM2", "VM3", "VM4", "VM5", "VM6", "VM7", "VM8", "VM9"]}
    vesa_all = trimesh.util.concatenate(list(vm_meshes_35.values()))
    vb = vesa_all.bounds
    print(
        f"In-Cabinet VESA Mount Bounds (35 mm mon): "
        f"X=[{vb[0][0]:.1f}, {vb[1][0]:.1f}], Y=[{vb[0][1]:.1f}, {vb[1][1]:.1f}], Z=[{vb[0][2]:.1f}, {vb[1][2]:.1f}]"
    )
    vesa_all.export(str(PREVIEW_DIR / "vesa_assembled_preview.stl"))

    # Helper: transform world mesh into clean upright screen-local (X=+u, Y=-w, Z=+v) coords (det=+1, NO reflection!)
    inv_c_back = np.linalg.inv(mat_c_back)
    rot_xwv = np.array([
        [1, 0, 0, 0],
        [0, 0, -1, 0],
        [0, 1, 0, 0],
        [0, 0, 0, 1],
    ], dtype=np.float64)
    assert abs(np.linalg.det(rot_xwv[:3, :3]) - 1.0) < 1e-6

    def to_simple(m_w: trimesh.Trimesh) -> trimesh.Trimesh:
        mc = m_w.copy()
        mc.apply_transform(inv_c_back)
        mc.apply_transform(rot_xwv)
        return mc

    c_loc = to_simple(c_union)
    mon_loc = to_simple(mon_world)
    vm_loc = {k: to_simple(m) for k, m in vm_meshes_35.items()}

    # 5. Render IKEA Diagram 1: step_09b_vesa_mount_assembly.png (Exploded 9-Part VESA Kit)
    # In to_simple: Panel C is at Y=0, mount extends into -Y (toward viewer at azim=-62)!
    # -X (VM1/VM3/VM6/VM8) is on LEFT; +X (VM2/VM4/VM7/VM9) is on RIGHT!
    fig = plt.figure(figsize=(14.4, 9.0), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    ikea.draw_ikea_header(
        fig, "STEP 9B",
        "Assemble 9-Part Universal VESA Mount Bridge (VM1–VM9)",
        ["VM1", "VM2", "VM3", "VM4", "VM5", "VM6", "VM7", "VM8", "VM9"],
        ["8× M4×30 + 4× M4×25", "12× Nut · 16× Washer", "Epoxy"],
    )
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.85], projection="3d")

    vm1_exp = vm_loc["VM1"].copy()
    vm2_exp = vm_loc["VM2"].copy()
    vm5_exp = vm_loc["VM5"].copy().apply_translation([0.0, -32.0, 0.0])
    vm3_exp = vm_loc["VM3"].copy().apply_translation([-12.0, -74.0, 0.0])
    vm4_exp = vm_loc["VM4"].copy().apply_translation([+12.0, -74.0, 0.0])
    vm8_exp = vm_loc["VM8"].copy().apply_translation([-16.0, -128.0, 0.0])
    vm9_exp = vm_loc["VM9"].copy().apply_translation([+16.0, -128.0, 0.0])
    vm6_exp = vm_loc["VM6"].copy()
    vm7_exp = vm_loc["VM7"].copy()

    items_9b = [
        (c_loc, ikea.MUTED_GRAY, 0.24),
        (mon_loc, "#3a4354", 0.34),
        (vm1_exp, ikea.HIGHLIGHT_TEAL, 1.0),
        (vm2_exp, ikea.HIGHLIGHT_TEAL, 1.0),
        (vm3_exp, ikea.HIGHLIGHT_ORANGE, 1.0),
        (vm4_exp, ikea.HIGHLIGHT_ORANGE, 1.0),
        (vm5_exp, ikea.HIGHLIGHT_GOLD, 1.0),
        (vm6_exp, ikea.HIGHLIGHT_BLUE, 1.0),
        (vm7_exp, ikea.HIGHLIGHT_BLUE, 1.0),
        (vm8_exp, HIGHLIGHT_PURPLE, 1.0),
        (vm9_exp, HIGHLIGHT_PURPLE, 1.0),
    ]
    ikea.render_3d_scene(ax, items_9b, elev=20, azim=-56, pad_frac=0.44)
    ov = ikea.make_overlay_axes(fig, ax)

    # Assembly motion arrows: VM3<->VM4 puzzle join, VM5->Monitor, VM8->VM3/VM1, VM9->VM4/VM2
    ikea.draw_overlay_arrow_3d(fig, ax, ov, np.array([18, -125, 0]), np.array([2, -125, 0]))
    ikea.draw_overlay_arrow_3d(fig, ax, ov, np.array([-18, -125, 0]), np.array([-2, -125, 0]))
    ikea.draw_overlay_arrow_3d(fig, ax, ov, np.array([0, -68, 0]), np.array([0, -38, 0]))
    # VM8 -> VM3 & VM1
    ikea.draw_overlay_arrow_3d(fig, ax, ov, np.array([-178, -180, 0]), np.array([-178, -134, 0]), color="#7b2cbf")
    ikea.draw_overlay_arrow_3d(fig, ax, ov, np.array([-206, -175, 0]), np.array([-196, -86, 0]), color="#d62828")
    # VM9 -> VM4 & VM2
    ikea.draw_overlay_arrow_3d(fig, ax, ov, np.array([178, -180, 0]), np.array([178, -134, 0]), color="#7b2cbf")
    ikea.draw_overlay_arrow_3d(fig, ax, ov, np.array([206, -175, 0]), np.array([196, -86, 0]), color="#d62828")

    # Non-overlapping perimeter callouts (Left parts on LEFT, Right parts on RIGHT!)
    ikea.draw_overlay_badge(fig, ax, ov, np.array([-202, -55, 36]), (0.13, 0.72), "VM1 Left Riser\n(Flat Face + Nut Track)", "#e6f7f5")
    ikea.draw_overlay_badge(fig, ax, ov, np.array([202, -55, 36]), (0.87, 0.72), "VM2 Right Riser\n(Flat Face + Nut Track)", "#e6f7f5")
    ikea.draw_overlay_badge(fig, ax, ov, np.array([-95, -125, 22]), (0.16, 0.90), "VM3 Crossbar L (370 mm)", "#fff3e6")
    ikea.draw_overlay_badge(fig, ax, ov, np.array([95, -125, 22]), (0.84, 0.90), "VM4 Crossbar R (370 mm)", "#fff3e6")
    ikea.draw_overlay_badge(fig, ax, ov, np.array([0, -74, 52]), (0.50, 0.94), "VM5 Dual-VESA Hub (75 & 100)", "#fffbe6")
    ikea.draw_overlay_badge(fig, ax, ov, np.array([-195, -195, -18]), (0.14, 0.36), "VM8 90° L-Bracket (L)\n(4× M4×30 Bolts)", "#f3e8ff")
    ikea.draw_overlay_badge(fig, ax, ov, np.array([195, -195, -18]), (0.86, 0.36), "VM9 90° L-Bracket (R)\n(4× M4×30 Bolts)", "#f3e8ff")
    ikea.draw_overlay_badge(fig, ax, ov, np.array([-110, -22, -162]), (0.20, 0.11), "VM6 Bottom Cradle", "#ebf3fa")
    ikea.draw_overlay_badge(fig, ax, ov, np.array([110, -22, -162]), (0.80, 0.11), "VM7 Bottom Cradle", "#ebf3fa")

    p_9b = IKEA_DIR / "step_09b_vesa_mount_assembly.png"
    fig.savefig(p_9b)
    plt.close(fig)

    # 6. Render IKEA Diagram 2: step_09c_vesa_in_cabinet.png (Assembled Cutaway Inside Cabinet)
    fig = plt.figure(figsize=(14.4, 9.0), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    ikea.draw_ikea_header(
        fig, "STEP 9C",
        "VESA Mount Installed Behind Screen Panel C (Back Cutaway)",
        ["C1–C4", "VM1–VM9", "Monitor"],
        ["3 mm Hex Key", "8× M4×30 Bolts", "Zero Collisions"],
    )
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.85], projection="3d")

    shell_cut = [by_code[c]["world"] for c in by_code if not c.startswith(("B", "SR"))]
    items_9c = [(m, ikea.MUTED_GRAY, 0.78) for m in shell_cut]
    items_9c.extend([
        (mon_world, "#3a4354", 0.44),
        (vm_meshes_35["VM1"], ikea.HIGHLIGHT_TEAL, 1.0),
        (vm_meshes_35["VM2"], ikea.HIGHLIGHT_TEAL, 1.0),
        (vm_meshes_35["VM3"], ikea.HIGHLIGHT_ORANGE, 1.0),
        (vm_meshes_35["VM4"], ikea.HIGHLIGHT_ORANGE, 1.0),
        (vm_meshes_35["VM5"], ikea.HIGHLIGHT_GOLD, 1.0),
        (vm_meshes_35["VM6"], ikea.HIGHLIGHT_BLUE, 1.0),
        (vm_meshes_35["VM7"], ikea.HIGHLIGHT_BLUE, 1.0),
        (vm_meshes_35["VM8"], HIGHLIGHT_PURPLE, 1.0),
        (vm_meshes_35["VM9"], HIGHLIGHT_PURPLE, 1.0),
    ])
    ikea.render_3d_scene(ax, items_9c, elev=18, azim=-36, pad_frac=0.40)
    ov = ikea.make_overlay_axes(fig, ax)

    # Anchor VM1 slightly lower so VM8 and VM1 leader lines never cross
    vm1_low_anchor = vm_meshes_35["VM1"].centroid - v_w * 28.0
    ikea.draw_overlay_badge(fig, ax, ov, vm_meshes_35["VM5"].centroid, (0.78, 0.84), "VM5 Hub Bolted to Monitor", "#fffbe6")
    ikea.draw_overlay_badge(fig, ax, ov, vm_meshes_35["VM3"].centroid, (0.18, 0.79), "VM3 + VM4 Shortened Brace\n(10 mm Side Clearance)", "#fff3e6")
    ikea.draw_overlay_badge(fig, ax, ov, vm_meshes_35["VM8"].centroid, (0.15, 0.56), "VM8 90° L-Bracket (L)\n(Bridges VM3 → VM1)", "#f3e8ff")
    ikea.draw_overlay_badge(fig, ax, ov, vm_meshes_35["VM9"].centroid, (0.84, 0.62), "VM9 90° L-Bracket (R)\n(Bridges VM4 → VM2)", "#f3e8ff")
    ikea.draw_overlay_badge(fig, ax, ov, vm1_low_anchor, (0.15, 0.34), "VM1 Slotted Riser (20–65 mm)", "#e6f7f5")
    ikea.draw_overlay_badge(fig, ax, ov, vm_meshes_35["VM2"].centroid, (0.84, 0.38), "VM2 Slotted Riser (20–65 mm)", "#e6f7f5")
    ikea.draw_overlay_badge(fig, ax, ov, vm_meshes_35["VM6"].centroid, (0.24, 0.14), "VM6 & VM7 Bottom Cradles", "#ebf3fa")

    p_9c = IKEA_DIR / "step_09c_vesa_in_cabinet.png"
    fig.savefig(p_9c)
    plt.close(fig)

    # 7. Render NEW IKEA Diagram 3: step_09d_vesa_corner_closeup.png (Two-Panel 90-deg Joint Close-Up!)
    # In to_simple: X=+u (Left=-195), Y=-w (Panel C at Y=0, rear at Y=-118), Z=+v (UP=+Z)
    fig = plt.figure(figsize=(15.0, 9.0), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    ikea.draw_ikea_header(
        fig, "STEP 9D",
        "90° Corner Joint Close-Up — Connecting VM3+VM4 to VM1+VM2 via VM8/VM9",
        ["VM1", "VM8", "VM3 (Mirror: VM2 · VM9 · VM4)"],
        ["4× M4×30 / Side", "4× M4 Nuts", "6× Washers"],
    )

    # Crop VM3 to left outer segment X in [-185, -100]
    vm3_crop_local = vm3_centered ^ mf.Manifold.cube([95.0, 80.0, 30.0]).translate([-190.0, -40.0, -5.0])
    w_bar_35 = MON_DEPTH + HUB_T  # 45.0 mm (Y_simple = -45.0)
    mat_bar_w_35 = mat_c_back @ trimesh.transformations.translation_matrix([0.0, 0.0, w_bar_35])
    vm3_crop_loc = to_simple(base.manifold_to_trimesh(base.transform_manifold(vm3_crop_local, mat_bar_w_35)))

    # Semi-exploded Left Corner Assembly in (X, Y=-w, Z=+v):
    # VM1 stays at X in [-219, -195], Y in [-118, 0]
    # VM3 stays at X in [-185, -95], Y in [-57, -45] (ribs to -61)
    # VM8 shifted (+10 in X, -32 in Y) so BOTH perpendicular M4 bolt stacks are completely separated!
    d_vm8 = np.array([10.0, -32.0, 0.0])
    vm1_c = vm_loc["VM1"].copy()
    vm3_c = vm3_crop_loc.copy()
    vm8_c = vm_loc["VM8"].copy().apply_translation(d_vm8)

    bolt_proto = make_m4_bolt_mesh(30.0)
    washer_proto = make_m4_washer_mesh()
    nut_proto = make_m4_nut_mesh()

    hw_bolts = []
    hw_washers = []
    hw_nuts = []

    # (A) 2x Front-to-Back Crossbar Bolts along -Y (+w) at X = -152 (= -162 + d_vm8[0]), Z = +-18
    # Head + front washer clearly visible in the 32 mm gap between VM3 and VM8; rear washer + gold nut behind VM8!
    rot_z_to_negy = trimesh.transformations.rotation_matrix(+math.pi / 2.0, [1, 0, 0])  # +Z -> -Y
    bx_fb = -BRACKET_BAR_HOLE_ABS_X + d_vm8[0]  # -152.0
    for vb_z in [-SPLICE_Y, +SPLICE_Y]:
        b_m = bolt_proto.copy().apply_transform(rot_z_to_negy).apply_translation([bx_fb, -w_bar_35 - 24.0, vb_z])
        w_front = washer_proto.copy().apply_transform(rot_z_to_negy).apply_translation([bx_fb, -w_bar_35 - 28.0, vb_z])
        w_rear = washer_proto.copy().apply_transform(rot_z_to_negy).apply_translation([bx_fb, -(w_bar_35 + 22.0) + d_vm8[1] - 4.0, vb_z])
        n_rear = nut_proto.copy().apply_transform(rot_z_to_negy).apply_translation([bx_fb, -(w_bar_35 + 22.0) + d_vm8[1] - 8.5, vb_z])
        hw_bolts.append(b_m)
        hw_washers.extend([w_front, w_rear])
        hw_nuts.append(n_rear)

    # (B) 2x Sideways Riser Bolts along -X (from open cabinet interior toward VM1) at Y = -112.0, Z = +-18
    # Positioned cleanly to the right (head at X=-110, washer at X=-148) so they NEVER overlap the front-to-back nuts!
    rot_z_to_negx = trimesh.transformations.rotation_matrix(-math.pi / 2.0, [0, 1, 0])  # +Z -> -X
    w_r_bolt = w_bar_35 + ARM_T + BRACKET_RISER_HOLE_DW  # 80.0 mm -> Y = -80.0 (-112.0 with d_vm8)
    y_side_bolt = -w_r_bolt + d_vm8[1]  # -112.0
    for vb_z in [-SPLICE_Y, +SPLICE_Y]:
        b_m = bolt_proto.copy().apply_transform(rot_z_to_negx).apply_translation([-110.0, y_side_bolt, vb_z])
        w_in = washer_proto.copy().apply_transform(rot_z_to_negx).apply_translation([-148.0, y_side_bolt, vb_z])
        n_track = nut_proto.copy().apply_transform(rot_z_to_negx).apply_translation([-203.2, -w_r_bolt, vb_z])
        hw_bolts.append(b_m)
        hw_washers.append(w_in)
        hw_nuts.append(n_track)

    # --- LEFT PANEL of STEP 9D: Inside-Rear 3/4 Exploded View of the 90-deg Joint ---
    # azim=-62 spreads VM1 (left), VM8 (center-left), front-to-back nuts (X=-152), and sideways bolts (X=-110) cleanly!
    ax_l = fig.add_axes([0.02, 0.04, 0.54, 0.80], projection="3d")
    items_9d_l = [
        (vm1_c, ikea.HIGHLIGHT_TEAL, 1.0),
        (vm3_c, ikea.HIGHLIGHT_ORANGE, 1.0),
        (vm8_c, HIGHLIGHT_PURPLE, 1.0),
    ]
    items_9d_l.extend([(m, STEEL_DARK, 1.0) for m in hw_bolts])
    items_9d_l.extend([(m, STEEL_SILVER, 1.0) for m in hw_washers])
    items_9d_l.extend([(m, BRASS_GOLD, 1.0) for m in hw_nuts])

    ikea.render_3d_scene(ax_l, items_9d_l, elev=22, azim=-62, pad_frac=0.52)
    ov_l = ikea.make_overlay_axes(fig, ax_l)
    ov_l.text(
        0.50, 0.97, "A. INSIDE-REAR 3/4 VIEW: TWO PERPENDICULAR M4 BOLT AXES",
        fontsize=10.0, fontweight="bold", color=ikea.INK, ha="center", va="top",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#f1f5f9", edgecolor="#94a3b8", linewidth=1.0),
    )

    # Motion arrows for both perpendicular bolt axes (red = front-to-back, purple = sideways)
    ikea.draw_overlay_arrow_3d(fig, ax_l, ov_l, np.array([bx_fb, -62, 18]), np.array([bx_fb, -86, 18]), color="#d62828", lw=2.4)
    ikea.draw_overlay_arrow_3d(fig, ax_l, ov_l, np.array([-108, y_side_bolt, 18]), np.array([-172, y_side_bolt, 18]), color="#7b2cbf", lw=2.4)

    # Non-crossing, non-overlapping perimeter badges (each anchored on an unoccluded surface!)
    ikea.draw_overlay_badge(fig, ax_l, ov_l, np.array([-196, -45, 42]), (0.20, 0.86), "VM1 Flat Inner Face\n(X = -195 mm)", "#e6f7f5")
    ikea.draw_overlay_badge(fig, ax_l, ov_l, np.array([-122, -52, 24]), (0.79, 0.86), "VM3 Crossbar Arm\n(10 mm Gap to VM1!)", "#fff3e6")
    ikea.draw_overlay_badge(fig, ax_l, ov_l, np.array([-185, -112, 14]), (0.17, 0.44), "VM8 90° L-Bracket\n(45° Gusset + Teardrop Holes)", "#f3e8ff")
    ikea.draw_overlay_badge(fig, ax_l, ov_l, np.array([bx_fb, -(w_bar_35 + 22.0) + d_vm8[1] - 10.0, -18]), (0.24, 0.13), "2× M4×30 Front-to-Back Bolts\n+ 4× Washers + 2× Nuts", "#fff8e1")
    ikea.draw_overlay_badge(fig, ax_l, ov_l, np.array([-110.0, y_side_bolt, -18]), (0.76, 0.13), "2× M4×30 Sideways Bolts\n(Tighten Single-Handed!)", "#eef2ff")

    # --- RIGHT PANEL of STEP 9D: Outer-Rear 3/4 View of VM1 Anti-Rotation Hex-Nut Slide Channels ---
    # azim=-144 views from (-X, -Y) looking toward (+X, +Y): directly onto VM1's outer face & un-mirrored VM1 label!
    ax_r = fig.add_axes([0.57, 0.04, 0.41, 0.80], projection="3d")
    nut_slide_top = nut_proto.copy().apply_transform(rot_z_to_negx).apply_translation([-203.2, -128.0, +SPLICE_Y])
    nut_slide_bot = nut_proto.copy().apply_transform(rot_z_to_negx).apply_translation([-203.2, -128.0, -SPLICE_Y])
    nut_seat_top = nut_proto.copy().apply_transform(rot_z_to_negx).apply_translation([-203.2, -w_r_bolt, +SPLICE_Y])
    nut_seat_bot = nut_proto.copy().apply_transform(rot_z_to_negx).apply_translation([-203.2, -w_r_bolt, -SPLICE_Y])
    bolt_eng_top = bolt_proto.copy().apply_transform(rot_z_to_negx).apply_translation([-184.2, -w_r_bolt, +SPLICE_Y])
    bolt_eng_bot = bolt_proto.copy().apply_transform(rot_z_to_negx).apply_translation([-184.2, -w_r_bolt, -SPLICE_Y])

    items_9d_r = [
        (vm1_c, ikea.HIGHLIGHT_TEAL, 1.0),
        (vm_loc["VM8"], HIGHLIGHT_PURPLE, 0.85),
        (nut_slide_top, BRASS_GOLD, 1.0),
        (nut_slide_bot, BRASS_GOLD, 1.0),
        (nut_seat_top, BRASS_GOLD, 1.0),
        (nut_seat_bot, BRASS_GOLD, 1.0),
        (bolt_eng_top, STEEL_DARK, 1.0),
        (bolt_eng_bot, STEEL_DARK, 1.0),
    ]
    ikea.render_3d_scene(ax_r, items_9d_r, elev=20, azim=-144, pad_frac=0.50)
    ov_r = ikea.make_overlay_axes(fig, ax_r)
    ov_r.text(
        0.50, 0.97, "B. OUTER VIEW: ANTI-ROTATION M4 NUT TRACKS",
        fontsize=10.0, fontweight="bold", color=ikea.INK, ha="center", va="top",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#f1f5f9", edgecolor="#94a3b8", linewidth=1.0),
    )

    # Slide-in arrows from open rear entry of VM1 nut channels (Y=-138 -> -114)
    ikea.draw_overlay_arrow_3d(fig, ax_r, ov_r, np.array([-205, -138, +18]), np.array([-205, -114, +18]), color="#d62828", lw=2.5)
    ikea.draw_overlay_arrow_3d(fig, ax_r, ov_r, np.array([-205, -138, -18]), np.array([-205, -114, -18]), color="#d62828", lw=2.5)

    ikea.draw_overlay_badge(fig, ax_r, ov_r, np.array([-205, -128, 18]), (0.72, 0.84), "Slide M4 Hex Nuts In\nOpen Rear Entry (Even After Gluing!)", "#fff8e1")
    ikea.draw_overlay_badge(fig, ax_r, ov_r, np.array([-205, -80, 18]), (0.28, 0.78), "7.4 mm Anti-Rotation Track\n(No Rear Wrench Needed)", "#e6f7f5")
    ikea.draw_overlay_badge(fig, ax_r, ov_r, np.array([-214, -80, -18]), (0.72, 0.14), "M4×30 Tip at X=-214.2 mm\n(6.5 mm Clear of Side Panel SL)", "#eef2ff")
    ikea.draw_overlay_badge(fig, ax_r, ov_r, np.array([-215, -10, -40]), (0.24, 0.14), "24×110 mm Outward Glue Foot\n+ 45° Buttresses", "#e6f7f5")

    p_9d = IKEA_DIR / "step_09d_vesa_corner_closeup.png"
    fig.savefig(p_9d)
    plt.close(fig)

    # Copy all 3 PNGs into build-guide/static/img/
    for png in [p_9b, p_9c, p_9d]:
        shutil.copy2(png, DOCS_IMG_DIR / png.name)

    # 8. Write updated preview/vesa_manifest.json with all 9 parts, kit plate, verified hardware BOM & clearances
    hardware_bom = [
        {
            "qty": 4,
            "fastener": "M4 x 25 mm flat-head countersunk screws",
            "location": "VM5 front 45-deg countersinks -> VM3+VM4 rear captive hex nuts",
        },
        {
            "qty": 8,
            "fastener": "M4 x 30 mm socket-head (or pan-head) bolts",
            "location": "4x clamp VM3/VM4 outer slots to VM8/VM9 crossbar flange; 4x clamp VM8/VM9 riser flange sideways into VM1/VM2 depth slots",
        },
        {
            "qty": 12,
            "fastener": "M4 hex nuts",
            "location": "4x in VM3/VM4 rear captive pockets; 4x on VM8/VM9 crossbar flange rear; 4x slid into VM1/VM2 outer anti-rotation hex-nut channels",
        },
        {
            "qty": 16,
            "fastener": "M4 flat washers (9 mm OD)",
            "location": "4x on VM5 monitor VESA screws; 8x on VM3/VM4 <-> VM8/VM9 bolts (2 per bolt); 4x under bolt heads on VM8/VM9 <-> VM1/VM2 riser bolts (1 per bolt)",
        },
        {
            "qty": 4,
            "fastener": "M4 x 12 mm (or 16 mm) pan-head screws",
            "location": "VM5 vertical VESA slots -> monitor 75x75 or 100x100 mm VESA threaded holes",
        },
    ]

    manifest_data = {
        "parts": vesa_records,
        "kit_plate": {
            "code": "VM1-9",
            "name": "46_vesa_mount_full_kit_plate",
            "stl_path": str(kit_path).replace("\\", "/"),
            "dims_mm": [round(float(d), 2) for d in k_dims],
            "volume_cm3": round(k_vol, 2),
            "component_count": k_comps,
            "min_part_clearance_mm": round(min_plate_gap, 2),
        },
        "hardware_bom": hardware_bom,
        "verified_clearances": {
            "monitor_depth_range_mm": [20.0, 65.0],
            "crossbar_to_riser_side_gap_mm": round(RISER_INNER_X - ARM_HALF_SPAN, 2),
            "bracket_to_crossbar_rib_gap_mm": 1.0,
            "riser_bolt_tip_to_side_panel_clearance_mm": round(base.W_INT / 2.0 - 214.2, 2),
            "riser_foot_to_side_panel_clearance_mm": round(base.W_INT / 2.0 - (RISER_INNER_X + RISER_FOOT_W), 2),
            "depth_sweep": depth_test_summary,
        },
        "diagrams": [
            "preview/ikea/step_09b_vesa_mount_assembly.png",
            "preview/ikea/step_09c_vesa_in_cabinet.png",
            "preview/ikea/step_09d_vesa_corner_closeup.png",
        ],
    }
    VESA_MANIFEST_PATH.write_text(json.dumps(manifest_data, indent=2), encoding="utf-8")
    print("Saved 10 VESA STLs (9 parts + 1 full kit plate), 3 IKEA diagrams (copied to build-guide/static/img/), and vesa_manifest.json successfully.")


if __name__ == "__main__":
    main()
