# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "manifold3d>=3.0.0",
#   "trimesh>=4.4.0",
#   "shapely>=2.0.0",
#   "numpy>=1.26.0",
#   "scipy>=1.11.0",
#   "pymupdf>=1.24.0",
# ]
# ///
"""
Parametric CAD generator converting ILTMS-Bar-Top-Arcade-Plans-v21gyn.pdf
into 3D-printable interlocking STL files sized for a 340 x 340 x 340 mm printer.

Every panel tile is printed flat on Z=0 with zero supports, strictly capped at
<= 325 x 325 x 325 mm. In-plane panel splits use flared dovetail/puzzle tabs
with 0.15 mm registration lands and 0.50 mm recessed middle glue channels.
Permanent cross-panels mate into blind mortise-and-tenon pockets on the inner
faces of the side panels, leaving outer cabinet sides completely smooth.
Control Panel (A) and Back Panel (B) rest on integrated side ledges with
captive M4 hex nut pockets for tool-accessible servicing.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import reduce
from pathlib import Path

import manifold3d as mf
import numpy as np
import pymupdf
import trimesh
from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.affinity import rotate as shp_rotate, translate as shp_translate

# =============================================================================
# TOP-LEVEL USER-TUNABLE PARAMETERS
# =============================================================================
PDF_PATH = Path("ILTMS-Bar-Top-Arcade-Plans-v21gyn.pdf")
STL_DIR = Path("stls")
PREVIEW_DIR = Path("preview")

# Printer & build-plate limits
BED_LIMIT_MM = 340.0
MAX_TILE_MM = 325.0  # >= 15 mm safety margin inside 340 mm bed

# Cabinet scale & panel thickness (1:1 full scale, 1/2" plywood equivalent)
W_INT = 17.375 * 25.4  # 441.325 mm interior cavity width
PANEL_T = 12.7  # 1/2" panel thickness

# Joint tolerances & glue channels (test with 00_fit_test_coupon.stl first!)
FIT_CLEARANCE = 0.15  # Per-side slip/press-fit clearance on registration lands
GLUE_CHANNEL_DEPTH = 0.50  # Recessed pocket depth in middle band for adhesive
GLUE_LAND_Z = 2.50  # Top & bottom solid registration bands (mm)
ELEPHANT_CHAMFER = 0.35  # Bottom Z=0 entry relief on female sockets (mm)
REMOVABLE_CLEARANCE = 0.30  # Gap around removable Control (A) and Back (B) panels

# Blind mortise-and-tenon dimensions (permanent cross-panels -> side panels)
TENON_DEPTH = 5.00  # Tenon protrusion into side panel (45-deg bottom ramp = 0 supports!)
MORTISE_DEPTH = 5.50  # Blind pocket depth in side panel (0.50 mm bottom glue reservoir)
TENON_N_BOT = 2.00  # Tenon root bottom Z_print (leaves 2.0 mm lip on side panel)
TENON_N_TOP = 10.70  # Tenon top Z_print (leaves 2.0 mm lip on inner face)
TENON_THICK = TENON_N_TOP - TENON_N_BOT  # 8.70 mm root thickness

# Screen Panel (C) cutout parameters (0.0 = solid uncut panel per user choice)
# To cut a monitor opening later, set SCREEN_CUTOUT_W / H > 0 and re-run!
SCREEN_CUTOUT_W = 0.0
SCREEN_CUTOUT_H = 0.0
SCREEN_TOP_MARGIN = 50.0
ENABLE_VESA_BRIDGE = False  # Set True alongside cutout to generate rear VESA bridge

# Control Panel (A) hole diameters (centers extracted directly from PDF Page 19)
UTIL_BTN_DIA = 28.6  # Page 19 exact: 28.57 mm (1-1/8" standard arcade utility)
ACTION_BTN_DIA = 30.0  # Standard 30 mm Sanwa/arcade pushbuttons (Page 19 PDF draws 32.43 mm)
JOYSTICK_HOLE_DIA = 25.4  # 1" joystick shaft hole (Page 19 exact: 25.56 mm)
JOYSTICK_RECESS_DEPTH = 0.0  # Optional underside pocket depth (mm) for short-shaft sticks

# M4 hardware for removable Control Panel (A) & Back Panel (B)
M4_CLEARANCE_DIA = 4.4
M4_NUT_AF = 7.2  # Across-flats for standard M4 hex nut (7.0 mm nominal + 0.2)
M4_NUT_DEPTH = 3.6

# Marquee assembly parameters
MARQUEE_LEXAN_RECESS = 3.4  # Pocket depth for 1/8" (3.175 mm) Lexan or printable K
PRINTABLE_K_THICKNESS = 3.0  # Optional 3D-printable Panel K thickness
SPEAKER_GRILLE_ENABLED = True  # Stereo speaker grilles in Marquee Underside (H)
BACK_VENT_ENABLED = True  # Cooling slots + power cord notch in Back Panel (B)

# Engraved inside part labels
LABEL_DEPTH = 0.80  # Deboss depth on 12.7 mm panels (mm)
LABEL_DEPTH_THIN = 0.60  # Deboss depth on 3.0 mm Panel K (mm)

# Side-panel tile split coordinates (chosen to clear all mortise pockets & cleats)
SIDE_SPLIT_Z1 = 210.0
SIDE_SPLIT_Z2 = 460.0
SIDE_SPLIT_Y_BOT = 215.0

# Control / Back / Screen / Floor sub-split coordinates
BACK_SPLIT_Z = 285.0


# =============================================================================
# GEOMETRY & MANIFOLD HELPERS
# =============================================================================
def set_circular_segments(n: int = 48) -> None:
    mf.set_circular_segments(n)


def polygon_to_cross_section(poly) -> mf.CrossSection:
    """Convert a Shapely Polygon or MultiPolygon (with optional holes) to a manifold3d CrossSection."""
    if not poly.is_valid:
        poly = poly.buffer(0)
    geoms = list(poly.geoms) if hasattr(poly, "geoms") else [poly]
    contours = []
    for g in geoms:
        if g.geom_type != "Polygon" or g.is_empty:
            continue
        g = orient(g, sign=1.0)  # Enforce CCW outer ring and CW holes for manifold3d
        contours.append(list(g.exterior.coords)[:-1])
        for interior in g.interiors:
            contours.append(list(interior.coords)[:-1])
    return mf.CrossSection(contours)


def extrude_polygon(poly: Polygon, height: float, z0: float = 0.0) -> mf.Manifold:
    """Extrude a Shapely Polygon along +Z from z0 to z0 + height."""
    cs = polygon_to_cross_section(poly)
    m = mf.Manifold.extrude(cs, height)
    if z0 != 0.0:
        m = m.translate([0.0, 0.0, z0])
    return m


def manifold_to_trimesh(m: mf.Manifold) -> trimesh.Trimesh:
    """Convert a manifold3d Manifold to a clean Trimesh object."""
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3]
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    return trimesh.Trimesh(vertices=verts, faces=tris, process=False)


def transform_points(mat: np.ndarray, pts: np.ndarray) -> np.ndarray:
    """Apply 4x4 homogeneous transform matrix to Nx3 points."""
    hom = np.hstack([pts, np.ones((len(pts), 1))])
    return (mat @ hom.T).T[:, :3]


def transform_manifold(m: mf.Manifold, mat4: np.ndarray) -> mf.Manifold:
    """Apply a 4x4 rigid affine transform matrix to a Manifold."""
    # manifold3d expects 3x4 row-major matrix
    return m.transform(mat4[:3, :])


def make_rigid_frame(origin: np.ndarray, u_axis: np.ndarray, v_axis: np.ndarray, w_axis: np.ndarray) -> np.ndarray:
    """Build 4x4 matrix mapping local (u, v, w) -> world (X, Y, Z)."""
    mat = np.eye(4, dtype=np.float64)
    mat[:3, 0] = u_axis
    mat[:3, 1] = v_axis
    mat[:3, 2] = w_axis
    mat[:3, 3] = origin
    # Verify right-handed determinant == +1
    det = np.linalg.det(mat[:3, :3])
    if abs(det - 1.0) > 1e-5:
        raise ValueError(f"Non-rigid frame determinant: {det}")
    return mat


def hex_nut_polygon(cx: float, cy: float, af: float) -> Polygon:
    """Create a 6-sided polygon for a hex nut with across-flats width `af`."""
    r = af / math.sqrt(3.0)
    pts = [(cx + r * math.cos(math.radians(60 * i + 30)), cy + r * math.sin(math.radians(60 * i + 30))) for i in range(6)]
    return Polygon(pts)


def stadium_slot(cx: float, cy: float, length: float, width: float, horizontal: bool = True) -> Polygon:
    """Create a rounded stadium slot centered at (cx, cy)."""
    r = width / 2.0
    half = max(0.0, length / 2.0 - r)
    if horizontal:
        return box(cx - half, cy - 0.01, cx + half, cy + 0.01).buffer(r, quad_segs=16)
    return box(cx - 0.01, cy - half, cx + 0.01, cy + half).buffer(r, quad_segs=16)


# Single-stroke geometric vector font in normalized [0..0.6] x [0..1.0] box
FONT_STROKES: dict[str, list[list[tuple[float, float]]]] = {
    "A": [[(0.0, 0.0), (0.3, 1.0), (0.6, 0.0)], [(0.11, 0.36), (0.49, 0.36)]],
    "B": [
        [(0.0, 0.0), (0.0, 1.0), (0.42, 1.0), (0.56, 0.86), (0.56, 0.64), (0.42, 0.52), (0.0, 0.52)],
        [(0.42, 0.52), (0.58, 0.40), (0.58, 0.14), (0.42, 0.0), (0.0, 0.0)],
    ],
    "C": [[(0.58, 0.84), (0.42, 1.0), (0.18, 1.0), (0.0, 0.82), (0.0, 0.18), (0.18, 0.0), (0.42, 0.0), (0.58, 0.16)]],
    "D": [[(0.0, 0.0), (0.0, 1.0), (0.38, 1.0), (0.58, 0.80), (0.58, 0.20), (0.38, 0.0), (0.0, 0.0)]],
    "E": [[(0.56, 1.0), (0.0, 1.0), (0.0, 0.0), (0.56, 0.0)], [(0.0, 0.52), (0.44, 0.52)]],
    "F": [[(0.56, 1.0), (0.0, 1.0), (0.0, 0.0)], [(0.0, 0.52), (0.44, 0.52)]],
    "G": [[(0.58, 0.84), (0.42, 1.0), (0.18, 1.0), (0.0, 0.82), (0.0, 0.18), (0.18, 0.0), (0.46, 0.0), (0.58, 0.16), (0.58, 0.46), (0.32, 0.46)]],
    "H": [[(0.0, 0.0), (0.0, 1.0)], [(0.58, 0.0), (0.58, 1.0)], [(0.0, 0.52), (0.58, 0.52)]],
    "I": [[(0.12, 1.0), (0.48, 1.0)], [(0.30, 1.0), (0.30, 0.0)], [(0.12, 0.0), (0.48, 0.0)]],
    "J": [[(0.52, 1.0), (0.52, 0.22), (0.36, 0.0), (0.14, 0.0), (0.0, 0.18)]],
    "K": [[(0.0, 0.0), (0.0, 1.0)], [(0.58, 1.0), (0.0, 0.44), (0.58, 0.0)]],
    "L": [[(0.0, 1.0), (0.0, 0.0), (0.56, 0.0)]],
    "M": [[(0.0, 0.0), (0.0, 1.0), (0.30, 0.44), (0.60, 1.0), (0.60, 0.0)]],
    "N": [[(0.0, 0.0), (0.0, 1.0), (0.58, 0.0), (0.58, 1.0)]],
    "O": [[(0.18, 0.0), (0.42, 0.0), (0.58, 0.18), (0.58, 0.82), (0.42, 1.0), (0.18, 1.0), (0.0, 0.82), (0.0, 0.18), (0.18, 0.0)]],
    "P": [[(0.0, 0.0), (0.0, 1.0), (0.42, 1.0), (0.58, 0.84), (0.58, 0.62), (0.42, 0.48), (0.0, 0.48)]],
    "R": [[(0.0, 0.0), (0.0, 1.0), (0.42, 1.0), (0.58, 0.84), (0.58, 0.62), (0.42, 0.48), (0.0, 0.48)], [(0.34, 0.48), (0.58, 0.0)]],
    "S": [[(0.56, 0.86), (0.42, 1.0), (0.16, 1.0), (0.0, 0.84), (0.0, 0.64), (0.14, 0.52), (0.44, 0.44), (0.58, 0.30), (0.58, 0.14), (0.42, 0.0), (0.14, 0.0), (0.0, 0.14)]],
    "T": [[(0.0, 1.0), (0.60, 1.0)], [(0.30, 1.0), (0.30, 0.0)]],
    "0": [[(0.18, 0.0), (0.42, 0.0), (0.58, 0.18), (0.58, 0.82), (0.42, 1.0), (0.18, 1.0), (0.0, 0.82), (0.0, 0.18), (0.18, 0.0)], [(0.08, 0.14), (0.50, 0.86)]],
    "1": [[(0.14, 0.78), (0.34, 1.0), (0.34, 0.0)], [(0.12, 0.0), (0.54, 0.0)]],
    "2": [[(0.02, 0.80), (0.16, 1.0), (0.44, 1.0), (0.58, 0.82), (0.58, 0.64), (0.0, 0.0), (0.58, 0.0)]],
    "3": [[(0.02, 0.84), (0.18, 1.0), (0.44, 1.0), (0.58, 0.84), (0.58, 0.64), (0.42, 0.52), (0.24, 0.52)], [(0.42, 0.52), (0.58, 0.38), (0.58, 0.16), (0.44, 0.0), (0.16, 0.0), (0.0, 0.16)]],
    "4": [[(0.46, 0.0), (0.46, 1.0), (0.0, 0.34), (0.60, 0.34)]],
    "5": [[(0.56, 1.0), (0.04, 1.0), (0.02, 0.56), (0.40, 0.58), (0.58, 0.42), (0.58, 0.16), (0.42, 0.0), (0.14, 0.0), (0.0, 0.14)]],
    "6": [[(0.52, 0.88), (0.38, 1.0), (0.18, 1.0), (0.0, 0.80), (0.0, 0.18), (0.18, 0.0), (0.44, 0.0), (0.58, 0.16), (0.58, 0.38), (0.44, 0.52), (0.0, 0.52)]],
    "7": [[(0.0, 1.0), (0.58, 1.0), (0.20, 0.0)]],
    "8": [[(0.18, 0.52), (0.02, 0.66), (0.02, 0.86), (0.18, 1.0), (0.42, 1.0), (0.58, 0.86), (0.58, 0.66), (0.42, 0.52), (0.18, 0.52), (0.0, 0.38), (0.0, 0.14), (0.16, 0.0), (0.44, 0.0), (0.60, 0.14), (0.60, 0.38), (0.42, 0.52)]],
    "9": [[(0.58, 0.48), (0.16, 0.48), (0.0, 0.64), (0.0, 0.84), (0.16, 1.0), (0.42, 1.0), (0.58, 0.84), (0.58, 0.18), (0.42, 0.0), (0.14, 0.0)]],
    "^": [[(0.30, 0.10), (0.30, 0.95)], [(0.08, 0.66), (0.30, 0.95), (0.52, 0.66)]],
}


def make_label_polygon(text: str, char_h: float, stroke_w: float, angle_deg: float = 0.0):
    """Build a centered 2D Shapely geometry for `text` rotated by `angle_deg`."""
    adv = char_h * 0.84
    char_w = char_h * 0.60
    total_w = max(0.1, (len(text) - 1) * adv + char_w)
    shapes = []
    for idx, ch in enumerate(text):
        strokes = FONT_STROKES.get(ch, [])
        x0 = idx * adv - total_w / 2.0
        y0 = -char_h / 2.0
        for pts in strokes:
            scaled = [(x0 + px * char_h, y0 + py * char_h) for px, py in pts]
            shapes.append(LineString(scaled).buffer(stroke_w / 2.0, cap_style=1, join_style=1, quad_segs=6))
    geom = unary_union(shapes)
    if angle_deg != 0.0:
        geom = shp_rotate(geom, angle_deg, origin=(0.0, 0.0))
    return geom


def make_debossed_label(
    text: str,
    cx: float,
    cy: float,
    z_top: float,
    depth: float,
    char_h: float,
    stroke_w: float,
    angle_deg: float = 0.0,
) -> mf.Manifold:
    """Create a 3D cutter Manifold positioned to deboss `text` down from `z_top` by `depth`."""
    geom = shp_translate(make_label_polygon(text, char_h, stroke_w, angle_deg), xoff=cx, yoff=cy)
    return extrude_polygon(geom, depth + 0.5, z0=z_top - depth)


# =============================================================================
# DUAL-ZONE PUZZLE SPLIT & BLIND MORTISE-TENON PRIMITIVES
# =============================================================================
@dataclass
class PuzzleTabSpec:
    neck_w: float = 14.0
    head_w: float = 22.0
    protrusion: float = 16.0
    fillet_r: float = 2.0


STD_TAB = PuzzleTabSpec(neck_w=14.0, head_w=22.0, protrusion=16.0, fillet_r=2.0)
SMALL_TAB = PuzzleTabSpec(neck_w=8.0, head_w=13.0, protrusion=10.0, fillet_r=1.2)
THIN_K_TAB = PuzzleTabSpec(neck_w=10.0, head_w=16.0, protrusion=11.0, fillet_r=1.5)


def build_puzzle_half_polygon(
    cut_coord: float,
    axis: str,
    tab_centers: list[float],
    spec: PuzzleTabSpec,
    direction: int = 1,
    extent: float = 1500.0,
) -> Polygon:
    """
    Build a large 2D half-plane polygon bounded along `axis` ('x' or 'y') at `cut_coord`,
    with smooth flared dovetail/puzzle tabs centered at `tab_centers`.
    If direction == +1, the solid half covers coords <= cut_coord and tabs protrude in +axis.
    If direction == -1, the solid half covers coords >= cut_coord and tabs protrude in -axis.
    """
    nw = spec.neck_w / 2.0
    hw = spec.head_w / 2.0
    p_len = spec.protrusion
    neck_l = p_len * 0.35

    def to_xy(n_val: float, t_val: float) -> tuple[float, float]:
        coord_n = cut_coord + direction * n_val
        return (coord_n, t_val) if axis == "x" else (t_val, coord_n)

    # Start with base half-plane
    if axis == "x":
        base = box(-extent, -extent, cut_coord, extent) if direction == 1 else box(cut_coord, -extent, extent, extent)
    else:
        base = box(-extent, -extent, extent, cut_coord) if direction == 1 else box(-extent, cut_coord, extent, extent)

    tabs = []
    for tc in tab_centers:
        # Slightly overlap into base (-2.0 mm) so union is seamless
        pts = [
            to_xy(-2.0, tc - nw),
            to_xy(neck_l, tc - nw),
            to_xy(p_len, tc - hw),
            to_xy(p_len, tc + hw),
            to_xy(neck_l, tc + nw),
            to_xy(-2.0, tc + nw),
        ]
        tab_poly = Polygon(pts)
        # Round corners cleanly while keeping base entry solid
        r = spec.fillet_r
        if r > 0:
            tab_poly = tab_poly.buffer(r, join_style=1, quad_segs=8).buffer(-r, join_style=1, quad_segs=8)
        tabs.append(tab_poly)

    if not tabs:
        return base
    merged = unary_union([base] + tabs)
    # Apply subtle inner corner fillet at the neck root by buffering +r then -r on the union
    r = spec.fillet_r
    if r > 0:
        merged = merged.buffer(r, join_style=1, quad_segs=8).buffer(-r, join_style=1, quad_segs=8)
    return merged


def split_solid_with_puzzle_seam(
    solid: mf.Manifold,
    thickness: float,
    cut_coord: float,
    axis: str,
    tab_centers: list[float],
    spec: PuzzleTabSpec = STD_TAB,
    clearance: float = FIT_CLEARANCE,
    glue_depth: float = GLUE_CHANNEL_DEPTH,
    land_z: float = GLUE_LAND_Z,
) -> tuple[mf.Manifold, mf.Manifold]:
    """
    Split a 3D panel Manifold (resting flat on Z in [0, thickness]) along `axis = cut_coord`
    into (male_half, female_half) using dual-zone flared puzzle joints:
      - Z in [0, land_z] and [thickness - land_z, thickness]: 0.15 mm slip/press-fit clearance
      - Z in [land_z + 0.5, thickness - land_z - 0.5]: additional 0.50 mm recessed glue reservoir
        with 45-degree chamfered transitions (zero overhangs!).
      - Female half includes 0.35 mm bottom elephant-foot entry chamfer.
    """
    half_2d = build_puzzle_half_polygon(cut_coord, axis, tab_centers, spec, direction=1)

    # Female cutter: uniform +clearance across full solid height (including ledges), plus bottom chamfer
    z_max_solid = max(thickness, float(solid.bounding_box()[5]))
    fem_main_2d = half_2d.buffer(clearance, join_style=1, quad_segs=8)
    fem_mask = extrude_polygon(fem_main_2d, z_max_solid + 2.0, z0=-1.0)
    if ELEPHANT_CHAMFER > 0 and thickness >= 6.0:
        fem_bot_2d = half_2d.buffer(clearance + ELEPHANT_CHAMFER, join_style=1, quad_segs=8)
        c1 = extrude_polygon(fem_bot_2d, 0.25, z0=-0.05)
        fem_mask = fem_mask + c1

    # Male mask: if thin panel (< 7 mm), keep uniform nominal profile (glue sits in seam gap);
    # for 12.7 mm panels, carve 45-deg stepped recessed middle glue channel!
    if thickness >= 2.0 * land_z + 2.0 and glue_depth > 0:
        ramp = glue_depth  # 45 deg means vertical transition height == horizontal recess
        n_steps = 4
        dz = ramp / n_steps
        z_bot_land = land_z
        z_top_land = thickness - land_z

        parts = []
        # Bottom solid registration land
        parts.append(extrude_polygon(half_2d, z_bot_land + 1.05, z0=-1.0))
        # Bottom 45-deg chamfer ramp
        for s_idx in range(1, n_steps + 1):
            frac = s_idx / n_steps
            p_step = half_2d.buffer(-glue_depth * frac, join_style=1, quad_segs=8)
            z_start = z_bot_land + (s_idx - 1) * dz
            parts.append(extrude_polygon(p_step, dz + 0.02, z0=z_start))
        # Middle recessed glue channel
        p_mid = half_2d.buffer(-glue_depth, join_style=1, quad_segs=8)
        z_mid_start = z_bot_land + ramp
        z_mid_end = z_top_land - ramp
        parts.append(extrude_polygon(p_mid, (z_mid_end - z_mid_start) + 0.02, z0=z_mid_start))
        # Top 45-deg chamfer ramp
        for s_idx in range(1, n_steps + 1):
            frac = 1.0 - (s_idx / n_steps)
            p_step = half_2d.buffer(-glue_depth * frac, join_style=1, quad_segs=8)
            z_start = z_mid_end + (s_idx - 1) * dz
            parts.append(extrude_polygon(p_step, dz + 0.02, z0=z_start))
        # Top solid registration land (extended past any ledges on Z_max)
        parts.append(extrude_polygon(half_2d, (z_max_solid + 1.0) - z_top_land, z0=z_top_land))

        male_mask = parts[0]
        for p in parts[1:]:
            male_mask = male_mask + p
    else:
        male_mask = extrude_polygon(half_2d, z_max_solid + 2.0, z0=-1.0)

    male_solid = solid ^ male_mask
    female_solid = solid - fem_mask
    return male_solid, female_solid


def build_tenon_and_mortise_pair(
    p0: np.ndarray,
    p1: np.ndarray,
    t_fracs: list[tuple[float, float]],
    x_side: float,
    x_dir: float,
    panel_thickness: float = PANEL_T,
) -> tuple[list[mf.Manifold], list[mf.Manifold], list[dict]]:
    """
    Create protruding tenon solids (for cross-panel) and matching oversized blind
    mortise pocket cutters (for side panel) along a cross-panel segment from p0->p1 in (Y, Z).
    `x_side` is the inner wall X coordinate of the side panel (-220.6625 or +220.6625).
    `x_dir` is -1 for Left side panel, +1 for Right side panel.
    Returns (tenon_solids_world, mortise_cutters_world, metadata_list).
    """
    dy = p1[0] - p0[0]
    dz = p1[1] - p0[1]
    seg_len = math.hypot(dy, dz)
    # Unit vector along edge (v_dir) and inward normal (w_dir) in (Y, Z)
    vy, vz = dy / seg_len, dz / seg_len
    # Inward perpendicular to segment inside panel thickness
    # Note: p0->p1 is along the outer face; inward into the panel is (-vz, vy) or (+vz, -vy),
    # caller passes p0->p1 oriented so inward normal is (-vz, vy)
    wy, wz = -vz, vy
    center_offset = panel_thickness / 2.0

    tenons = []
    mortises = []
    meta = []

    for f0, f1 in t_fracs:
        s0 = f0 * seg_len
        s1 = f1 * seg_len
        tenon_len = s1 - s0
        s_mid = 0.5 * (s0 + s1)

        half_s = tenon_len / 2.0
        n_bot = TENON_N_BOT
        n_top = TENON_N_TOP

        # Build tenon cross-section in (X_local, n) plane so bottom edge has a 45-deg
        # self-supporting ramp from (0, n_bot) up to (TENON_DEPTH, n_bot + TENON_DEPTH)
        # while top edge stays flat at n_top (zero supports needed when printed flat on Z_print=0!).
        if x_dir > 0:
            xn_poly = Polygon([
                (-1.5, n_bot),
                (0.0, n_bot),
                (TENON_DEPTH, n_bot + TENON_DEPTH),
                (TENON_DEPTH, n_top),
                (-1.5, n_top),
            ])
        else:
            xn_poly = Polygon([
                (1.5, n_bot),
                (0.0, n_bot),
                (-TENON_DEPTH, n_bot + TENON_DEPTH),
                (-TENON_DEPTH, n_top),
                (1.5, n_top),
            ])

        # Extrude xn_poly along s in [-half_s, +half_s]
        t_xns = extrude_polygon(xn_poly, tenon_len, z0=-half_s)

        # Carve 0.50 mm recessed glue pockets on both +/-s end walls (and top wall center)
        # leaving tight 0.15 mm press-fit registration bands at the front & back ends of each tenon!
        glue_half_s = half_s * 0.52
        px0 = 1.0 if x_dir > 0 else -TENON_DEPTH - 0.5
        px1 = TENON_DEPTH + 0.5 if x_dir > 0 else -1.0
        top_pocket_xn = box(min(px0, px1), n_top - GLUE_CHANNEL_DEPTH, max(px0, px1), n_top + 0.5)
        t_xns = t_xns - extrude_polygon(top_pocket_xn, 2.0 * glue_half_s, z0=-glue_half_s)

        # Map local (X_local, n, s) -> (s, n, X_local) using pure right-handed rotation/swap:
        # Let's map directly into world via rigid frame from (X_local, n, s):
        # X_world = x_side + X_local
        # Y_world = p0[0] + vy*(s_mid + s) + wy*n
        # Z_world = p0[1] + vz*(s_mid + s) + wz*n
        # Columns for input (X_local, n, s):
        # col0 (X_local) = (1, 0, 0), col1 (n) = (0, wy, wz), col2 (s) = (0, vy, vz)
        # Note det([(1,0,0), (0,wy,wz), (0,vy,vz)]) = wy*vz - wz*vy = -1!
        # Wait: mirror s -> -s inside extrude? Easier: negate s via z0=-half_s..+half_s is symmetric anyway,
        # OR map via (n, s, X_local) -> det = +1! Let's build mortise via (s, n, X_local) and transform t_xns to (s, n, X_local) using (X_local, n, s) with mirror?
        # No! Just reflect s by swapping columns: if we build t_box as intersection/extrusion in (s, n, X_local):
        # Wait: extruding xn_poly along s and permuting (X_local, n, s) -> (s, n, X_local) has det = -1 (inside-out!).
        # Instead, pass (-X_local, n, s) so col0 = (-1,0,0), col1=(0,wy,wz), col2=(0,vy,vz) -> det = +1!!
        # Let's verify: simply mirror xn_poly in X (-x) before extruding, then use frame with u=(-1,0,0), v=(0,wy,wz), w=(0,vy,vz)!
        xn_mirror = Polygon([(-px, py) for px, py in list(xn_poly.exterior.coords)[:-1]])
        t_xns = extrude_polygon(xn_mirror, tenon_len, z0=-half_s)
        top_p_mirror = box(-max(px0, px1), n_top - GLUE_CHANNEL_DEPTH, -min(px0, px1), n_top + 0.5)
        t_xns = t_xns - extrude_polygon(top_p_mirror, 2.0 * glue_half_s, z0=-glue_half_s)

        origin_xns = np.array([x_side, p0[0] + vy * s_mid, p0[1] + vz * s_mid], dtype=np.float64)
        mat_xns = make_rigid_frame(
            origin_xns,
            np.array([-1.0, 0.0, 0.0]),
            np.array([0.0, wy, wz]),
            np.array([0.0, vy, vz]),
        )

        # Mortise pocket cutter in (s, n, X_local): rectangular pocket across n_bot..n_top
        m_rect = box(
            -half_s - FIT_CLEARANCE,
            n_bot - FIT_CLEARANCE,
            half_s + FIT_CLEARANCE,
            n_top + FIT_CLEARANCE,
        )
        mx0 = -0.5 if x_dir > 0 else -MORTISE_DEPTH
        mx1 = MORTISE_DEPTH if x_dir > 0 else 0.5
        m_box = extrude_polygon(m_rect, mx1 - mx0, z0=mx0)
        # Mouth entry chamfer (0.35 mm wide at X=0 face)
        m_mouth = box(
            -half_s - FIT_CLEARANCE - 0.35,
            n_bot - FIT_CLEARANCE - 0.35,
            half_s + FIT_CLEARANCE + 0.35,
            n_top + FIT_CLEARANCE + 0.35,
        )
        mc0 = -0.5 if x_dir > 0 else -0.35
        mc1 = 0.35 if x_dir > 0 else 0.5
        m_box = m_box + extrude_polygon(m_mouth, mc1 - mc0, z0=mc0)

        mat_snx = make_rigid_frame(
            origin_xns,
            np.array([0.0, vy, vz]),
            np.array([0.0, wy, wz]),
            np.array([1.0, 0.0, 0.0]),
        )

        tenons.append(transform_manifold(t_xns, mat_xns))
        mortises.append(transform_manifold(m_box, mat_snx))
        meta.append({
            "x_side": x_side,
            "y_center": float(origin_xns[1] + wy * (0.5 * (n_bot + n_top))),
            "z_center": float(origin_xns[2] + wz * (0.5 * (n_bot + n_top))),
            "len": float(tenon_len),
        })

    return tenons, mortises, meta


# =============================================================================
# PDF VECTOR EXTRACTION (PAGE 20 SIDE PROFILE & PAGE 19 CONTROL HOLES)
# =============================================================================
def offset_line(p0: tuple[float, float], p1: tuple[float, float], dist_in: float) -> tuple[tuple[float, float], tuple[float, float]]:
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    return (p0[0] + nx * dist_in, p0[1] + ny * dist_in), (p1[0] + nx * dist_in, p1[1] + ny * dist_in)


def intersect_lines(l1: tuple[tuple[float, float], tuple[float, float]], l2: tuple[tuple[float, float], tuple[float, float]]) -> tuple[float, float]:
    (x1, y1), (x2, y2) = l1
    (x3, y3), (x4, y4) = l2
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / den
    py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / den
    return (px, py)


def horiz(z: float) -> tuple[tuple[float, float], tuple[float, float]]:
    return ((0.0, z), (500.0, z))


def vert(y: float) -> tuple[tuple[float, float], tuple[float, float]]:
    return ((y, 0.0), (y, 800.0))


def extract_pdf_geometry(pdf_path: Path) -> tuple[Polygon, dict[str, tuple[tuple[float, float], tuple[float, float]]], list[dict]]:
    """
    Extract exact Page 20 side profile (flattened at Z=0) and Page 19 button/joystick holes.
    Returns (side_poly_yz, outer_lines_dict, control_holes).
    """
    doc = pymupdf.open(str(pdf_path))
    s = 25.4 / 72.0

    # --- Page 20 Side Panel ---
    p20 = doc[19]
    d = p20.get_drawings()[1]
    pts: list[tuple[float, float]] = []
    segs: dict[str, tuple[tuple[float, float], tuple[float, float]]] = {}
    seg_names = {
        0: "bottom",
        2: "front_sloped",
        4: "front_nose",
        6: "ctrl_top",
        8: "screen",
        12: "marq_under",
        16: "marq_front",
        18: "marq_top",
        20: "marq_rear",
        22: "back",
    }

    for idx, it in enumerate(d["items"]):
        op = it[0]
        if op == "l":
            p0 = (it[1].x * s - 15.87, 718.16 - it[1].y * s)
            p1 = (it[2].x * s - 15.87, 718.16 - it[2].y * s)
            if idx == 0:
                p0 = (p0[0], 0.0)
                p1 = (p1[0], 0.0)
            if idx in seg_names:
                segs[seg_names[idx]] = (p0, p1)
            pts.append(p0)
        elif op == "c":
            cpts = [np.array([p.x * s - 15.87, 718.16 - p.y * s]) for p in it[1:]]
            # Flatten bottom-front / bottom-rear fillet endpoints smoothly onto Z >= 0
            if idx == 23:
                cpts[3][1] = 0.0
            elif idx == 1:
                cpts[0][1] = 0.0
                cpts[1][1] = 0.0
            for t in np.linspace(0.0, 1.0, 16, endpoint=False):
                pt = (1 - t) ** 3 * cpts[0] + 3 * (1 - t) ** 2 * t * cpts[1] + 3 * (1 - t) * t ** 2 * cpts[2] + t ** 3 * cpts[3]
                pts.append((float(pt[0]), max(0.0, float(pt[1]))))

    side_poly = Polygon(pts).buffer(0)
    # Clamp bottom strictly to Z >= 0 and rear strictly to Y >= 0
    side_poly = side_poly.intersection(box(0.0, 0.0, 500.0, 800.0))

    # --- Page 19 Control Panel Holes ---
    p19 = doc[18]
    raw_holes = []
    for dr in p19.get_drawings():
        if len(dr["items"]) == 4 and dr["items"][0][0] == "c" and abs((dr.get("width") or 0.0) - 1.0) < 0.01:
            r = dr["rect"]
            cx = (r.x0 + r.x1) / 2.0 * s
            cy = (r.y0 + r.y1) / 2.0 * s
            dia = r.width * s
            if dia > 5.0:
                raw_holes.append((cx, cy, dia))

    xs = [h[0] for h in raw_holes]
    x_mid = 0.5 * (min(xs) + max(xs))
    y_pat_center_pdf = 77.7  # Vertical center of button bounding box on Page 19

    holes = []
    for cx, cy, dia in raw_holes:
        if dia < 27.0:
            kind = "joystick"
            use_dia = JOYSTICK_HOLE_DIA
        elif dia < 30.0:
            kind = "utility"
            use_dia = UTIL_BTN_DIA
        else:
            kind = "action"
            use_dia = ACTION_BTN_DIA
        holes.append({
            "kind": kind,
            "x_cab": cx - x_mid,
            "dy_pdf": cy - y_pat_center_pdf,
            "pdf_dia": dia,
            "cut_dia": use_dia,
        })

    return side_poly, segs, holes


# =============================================================================
# MAIN CABINET BUILDER
# =============================================================================
def build_all() -> None:
    set_circular_segments(48)
    STL_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    side_poly, segs, ctrl_holes_raw = extract_pdf_geometry(PDF_PATH)

    G = 25.4  # 1" setback guide line
    T = PANEL_T
    X_LEFT_IN = -W_INT / 2.0
    X_LEFT_OUT = X_LEFT_IN - T
    X_RIGHT_IN = W_INT / 2.0
    X_RIGHT_OUT = X_RIGHT_IN + T

    # Guide lines in (Y, Z)
    l_front_out = offset_line(*segs["front_sloped"], G)
    l_front_in = offset_line(*segs["front_sloped"], G + T)
    l_ctrl_top = offset_line(*segs["ctrl_top"], G)
    Z_CTRL_TOP = l_ctrl_top[0][1]
    Z_CTRL_BOT = Z_CTRL_TOP - T

    l_screen_out = offset_line(*segs["screen"], G)
    l_screen_in = offset_line(*segs["screen"], G + T)
    l_screen_clr = offset_line(*segs["screen"], G - REMOVABLE_CLEARANCE)

    # Marquee lines (matched to Cut List F/G/H/I/J/K & Step 6-13)
    l_mu_out = offset_line(*segs["marq_under"], 19.05)
    l_mu_in = offset_line(*segs["marq_under"], 19.05 + T)
    l_mt_out = offset_line(*segs["marq_top"], 19.05)
    l_mt_in = offset_line(*segs["marq_top"], 19.05 + T)
    l_mr_out = offset_line(*segs["marq_rear"], 15.5)
    l_mr_in = offset_line(*segs["marq_rear"], 15.5 + T)
    l_mf_out = offset_line(*segs["marq_front"], G)
    Y_MF = intersect_lines(l_mf_out, horiz(585.0))[0]
    l_mf_vert = vert(Y_MF)

    # -------------------------------------------------------------------------
    # Cross-panel 2D (Y, Z) profiles (oriented with outer edge first p0->p1)
    # -------------------------------------------------------------------------
    z_b_top = intersect_lines(vert(T), l_mr_out)[1] - REMOVABLE_CLEARANCE
    poly_B_yz = Polygon([(0.0, 0.0), (T, 0.0), (T, z_b_top), (0.0, z_b_top)])

    p_d0 = intersect_lines(l_front_out, horiz(0.0))
    p_d1 = intersect_lines(l_front_out, horiz(Z_CTRL_BOT - REMOVABLE_CLEARANCE))
    poly_D_yz = Polygon([
        p_d0,
        p_d1,
        intersect_lines(l_front_in, horiz(Z_CTRL_BOT - REMOVABLE_CLEARANCE)),
        intersect_lines(l_front_in, horiz(0.0)),
    ])

    poly_E_yz = Polygon([
        (T + REMOVABLE_CLEARANCE, 0.0),
        intersect_lines(l_front_in, horiz(0.0)),
        intersect_lines(l_front_in, horiz(T)),
        (T + REMOVABLE_CLEARANCE, T),
    ])

    poly_A_yz = Polygon([
        intersect_lines(l_front_out, horiz(Z_CTRL_TOP)),
        intersect_lines(l_screen_clr, horiz(Z_CTRL_TOP)),
        intersect_lines(l_screen_clr, horiz(Z_CTRL_BOT)),
        intersect_lines(l_front_out, horiz(Z_CTRL_BOT)),
    ])

    p_c0 = intersect_lines(l_screen_out, horiz(Z_CTRL_BOT - 12.0))
    p_c1 = intersect_lines(l_screen_out, l_mu_in)
    poly_C_yz = Polygon([
        p_c0,
        p_c1,
        intersect_lines(l_screen_in, l_mu_in),
        intersect_lines(l_screen_in, horiz(Z_CTRL_BOT - 12.0)),
    ])

    p_h0 = intersect_lines(l_screen_out, l_mu_out)
    p_h1 = intersect_lines(l_mf_vert, l_mu_out)
    poly_H_yz = Polygon([
        p_h0,
        p_h1,
        intersect_lines(l_mf_vert, l_mu_in),
        intersect_lines(l_screen_out, l_mu_in),
    ])

    p_f0 = intersect_lines(l_mf_vert, l_mt_out)
    p_f1 = intersect_lines(l_mr_out, l_mt_out)
    poly_F_yz = Polygon([
        p_f0,
        p_f1,
        intersect_lines(l_mr_out, l_mt_in),
        intersect_lines(l_mf_vert, l_mt_in),
    ])

    p_g0 = intersect_lines(l_mt_in, l_mr_out)
    p_g1 = intersect_lines(vert(T), l_mr_out)
    poly_G_yz = Polygon([
        p_g0,
        p_g1,
        intersect_lines(vert(T), l_mr_in),
        intersect_lines(l_mt_in, l_mr_in),
    ])

    # Marquee pocket for 1/8" (3.175 mm) Lexan or 3.0 mm printable Panel K:
    # Front face at Y_MF - 0.2, back face at Y_K_BACK = Y_MF - 3.4
    Y_K_FRONT = Y_MF - 0.2
    Y_K_BACK = Y_MF - MARQUEE_LEXAN_RECESS
    Y_I_FRONT = Y_K_BACK
    Y_I_BACK = Y_I_FRONT - T

    z_h_top_kf = intersect_lines(vert(Y_K_FRONT), l_mu_in)[1]
    z_h_top_kb = intersect_lines(vert(Y_K_BACK), l_mu_in)[1]
    z_f_bot_kf = intersect_lines(vert(Y_K_FRONT), l_mt_in)[1]
    z_f_bot_kb = intersect_lines(vert(Y_K_BACK), l_mt_in)[1]

    # Printable Panel K (3.0 mm thick, seated at Y in [Y_K_BACK, Y_K_BACK + PRINTABLE_K_THICKNESS])
    z_k_bot = max(z_h_top_kf, z_h_top_kb) + 0.3
    z_k_top = min(z_f_bot_kf, z_f_bot_kb) - 0.3
    poly_K_yz = Polygon([
        (Y_K_BACK + PRINTABLE_K_THICKNESS, z_k_bot),
        (Y_K_BACK + PRINTABLE_K_THICKNESS, z_k_top),
        (Y_K_BACK, z_k_top),
        (Y_K_BACK, z_k_bot),
    ])

    # Marquee backing frame I_bottom & I_top (28.575 mm = 1-1/8" tall, at Y in [Y_I_BACK, Y_I_FRONT])
    I_H = 1.125 * 25.4  # 28.575 mm
    z_ib_bot_f = intersect_lines(vert(Y_I_FRONT), l_mu_in)[1]
    z_ib_bot_b = intersect_lines(vert(Y_I_BACK), l_mu_in)[1]
    z_ib_top = min(z_ib_bot_f, z_ib_bot_b) + I_H
    poly_I_bot_yz = Polygon([
        (Y_I_FRONT, z_ib_bot_f),
        (Y_I_FRONT, z_ib_top),
        (Y_I_BACK, z_ib_top),
        (Y_I_BACK, z_ib_bot_b),
    ])

    z_it_top_f = intersect_lines(vert(Y_I_FRONT), l_mt_in)[1]
    z_it_top_b = intersect_lines(vert(Y_I_BACK), l_mt_in)[1]
    z_it_bot = max(z_it_top_f, z_it_top_b) - I_H
    poly_I_top_yz = Polygon([
        (Y_I_FRONT, z_it_bot),
        (Y_I_FRONT, z_it_top_f),
        (Y_I_BACK, z_it_top_b),
        (Y_I_BACK, z_it_bot),
    ])

    # Marquee side trim strips J_left and J_right (25.4 mm wide along X, between I_bot and I_top)
    z_j_bot = z_ib_top + 0.15
    z_j_top = z_it_bot - 0.15
    poly_J_yz = Polygon([
        (Y_I_FRONT, z_j_bot),
        (Y_I_FRONT, z_j_top),
        (Y_I_BACK, z_j_top),
        (Y_I_BACK, z_j_bot),
    ])

    # Helper to create permanent cross-panel with blind mortise-and-tenon joints
    all_mortises_left: list[mf.Manifold] = []
    all_mortises_right: list[mf.Manifold] = []
    tenon_meta: dict[str, list[dict]] = {}

    def build_cross_panel_local(
        name: str,
        poly_yz: Polygon,
        p0_outer: tuple[float, float],
        p1_outer: tuple[float, float],
        x_span: tuple[float, float],
        tenon_fracs: list[tuple[float, float]] | None = None,
        flip_normal: bool = False,
    ) -> tuple[mf.Manifold, np.ndarray, float]:
        """
        Extrude `poly_yz` across `x_span`, attach optional blind tenons into Left & Right
        side panels, and return (solid_local, mat_local_to_world, v_length).
        Local frame has u = X (centered at 0), v along p0_outer->p1_outer, w inward (0 = outer face).
        """
        dx_w = x_span[1] - x_span[0]
        # Build extrusion in (X_world, Y_world, Z_world) first by constructing local frame
        dy = p1_outer[0] - p0_outer[0]
        dz = p1_outer[1] - p0_outer[1]
        L = math.hypot(dy, dz)
        vy, vz = dy / L, dz / L
        wy, wz = (-vz, vy) if not flip_normal else (vz, -vy)

        # Verify column determinant == +1 for u=(1,0,0), v=(0,vy,vz), w=(0,wy,wz)
        u_ax = np.array([1.0, 0.0, 0.0])
        v_ax = np.array([0.0, vy, vz])
        w_ax = np.array([0.0, wy, wz])
        det = np.linalg.det(np.column_stack([u_ax, v_ax, w_ax]))
        if det < 0:
            # Flip v_ax and swap p0/p1 orientation if needed so frame is strictly right-handed
            v_ax = -v_ax
            p0_ref = p1_outer
        else:
            p0_ref = p0_outer

        origin = np.array([0.0, p0_ref[0], p0_ref[1]], dtype=np.float64)
        mat_l2w = make_rigid_frame(origin, u_ax, v_ax, w_ax)
        mat_w2l = np.linalg.inv(mat_l2w)

        # Project poly_yz vertices to local (v, w)
        vw_pts = []
        for yv, zv in list(poly_yz.exterior.coords)[:-1]:
            rel_y = yv - origin[1]
            rel_z = zv - origin[2]
            v_coord = rel_y * v_ax[1] + rel_z * v_ax[2]
            w_coord = rel_y * w_ax[1] + rel_z * w_ax[2]
            vw_pts.append((v_coord, w_coord))
        poly_vw = Polygon(vw_pts).buffer(0)
        # Ensure min_w == 0 cleanly
        min_w = poly_vw.bounds[1]
        if abs(min_w) > 1e-4:
            origin = origin + w_ax * min_w
            mat_l2w = make_rigid_frame(origin, u_ax, v_ax, w_ax)
            mat_w2l = np.linalg.inv(mat_l2w)
            vw_pts = [(v, w - min_w) for v, w in vw_pts]
            poly_vw = Polygon(vw_pts).buffer(0)

        # Extrude poly_vw along X, then map (v, w, X) -> local (u=X, v, w)
        solid_vwx = extrude_polygon(poly_vw, dx_w, z0=x_span[0])
        # Map (X_in_z=x, v_in_x=v, w_in_y=w) -> local (u=X, v, w)
        # Swap axes with pure right-handed permutation matrix:
        # [u, v, w]^T = [[0,0,1],[1,0,0],[0,1,0]] * [v, w, X]^T (det = +1!)
        perm = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=np.float64)
        solid_local = transform_manifold(solid_vwx, perm)

        if tenon_fracs:
            # Build tenons on Left (x_side=X_LEFT_IN, x_dir=-1) and Right (x_side=X_RIGHT_IN, x_dir=+1)
            # Note: build_tenon_and_mortise_pair expects inward normal (-vz, vy)
            # If flip_normal was True, pass reversed segment (p1_outer, p0_outer) and flip fracs
            if flip_normal:
                tp0, tp1 = p1_outer, p0_outer
                use_fracs = [(1.0 - f1, 1.0 - f0) for f0, f1 in tenon_fracs]
            else:
                tp0, tp1 = p0_outer, p1_outer
                use_fracs = tenon_fracs

            t_left, m_left, meta_l = build_tenon_and_mortise_pair(tp0, tp1, use_fracs, X_LEFT_IN, -1.0, T)
            t_right, m_right, meta_r = build_tenon_and_mortise_pair(tp0, tp1, use_fracs, X_RIGHT_IN, +1.0, T)
            all_mortises_left.extend(m_left)
            all_mortises_right.extend(m_right)
            tenon_meta[name] = meta_l + meta_r

            for tw in t_left + t_right:
                solid_local = solid_local + transform_manifold(tw, mat_w2l)

        return solid_local, mat_l2w, poly_vw.bounds[2] - poly_vw.bounds[0]

    # -------------------------------------------------------------------------
    # 1. Build all cross-panels in local print coordinates
    # -------------------------------------------------------------------------
    # Panel A (Control Panel, removable, outer TOP face at Z=Z_CTRL_TOP down to Z_CTRL_BOT)
    # In local frame: u=X, v=Y (toward screen = -Y? Let's make v run toward front = +Y, w downward = -Z!)
    p_a_rear = (intersect_lines(l_screen_clr, horiz(Z_CTRL_TOP))[0], Z_CTRL_TOP)
    p_a_front = (intersect_lines(l_front_out, horiz(Z_CTRL_TOP))[0], Z_CTRL_TOP)
    solid_A_loc, mat_A, len_A = build_cross_panel_local(
        "A",
        poly_A_yz,
        p_a_rear,
        p_a_front,
        (X_LEFT_IN + REMOVABLE_CLEARANCE, X_RIGHT_IN - REMOVABLE_CLEARANCE),
        tenon_fracs=None,
        flip_normal=True,
    )
    # Wait: check v_axis of Panel A! u=(1,0,0), v=(0,+1,0) -> (-vz, vy) = (0, +1), flip_normal -> w=(0,0,-1)!
    # Check det([1,0,0],[0,1,0],[0,0,-1]) = -1 -> build_cross_panel_local flipped v_ax to (0,-1,0)!
    # Let's map Control Panel A holes via mat_A_inv from World (X, Y) so orientation is 100% invariant!
    mat_A_inv = np.linalg.inv(mat_A)
    y_cab_ctrl_center = 316.0  # Optimized center clearing Front D & Screen C cleanly
    ctrl_holes_world = []
    for h in ctrl_holes_raw:
        y_w = y_cab_ctrl_center + h["dy_pdf"]
        x_w = h["x_cab"]
        pt_loc = transform_points(mat_A_inv, np.array([[x_w, y_w, Z_CTRL_TOP]]))[0]
        r = h["cut_dia"] / 2.0
        hole_cyl = mf.Manifold.cylinder(T + 2.0, r, circular_segments=48).translate([pt_loc[0], pt_loc[1], -1.0])
        solid_A_loc = solid_A_loc - hole_cyl
        if h["kind"] == "joystick" and JOYSTICK_RECESS_DEPTH > 0:
            rec = extrude_polygon(
                box(pt_loc[0] - 32.0, pt_loc[1] - 48.0, pt_loc[0] + 32.0, pt_loc[1] + 48.0),
                JOYSTICK_RECESS_DEPTH + 1.0,
                z0=T - JOYSTICK_RECESS_DEPTH,
            )
            solid_A_loc = solid_A_loc - rec
        ctrl_holes_world.append({"kind": h["kind"], "x": x_w, "y": y_w, "dia": h["cut_dia"]})

    # M4 mounting holes on Control Panel A (4 holes matching side ledges)
    A_M4_Y = [272.0, 362.0]
    A_M4_X = [X_LEFT_IN + 8.5, X_RIGHT_IN - 8.5]
    a_m4_world = []
    for mx in A_M4_X:
        for my in A_M4_Y:
            pt_loc = transform_points(mat_A_inv, np.array([[mx, my, Z_CTRL_TOP]]))[0]
            # Clearance hole + subtle 1 mm 45-deg countersink on top face (w=0)
            c_hole = mf.Manifold.cylinder(T + 2.0, M4_CLEARANCE_DIA / 2.0, circular_segments=32).translate([pt_loc[0], pt_loc[1], -1.0])
            csink = mf.Manifold.cylinder(1.5, M4_CLEARANCE_DIA / 2.0 + 1.5, M4_CLEARANCE_DIA / 2.0, circular_segments=32).translate([pt_loc[0], pt_loc[1], -0.1])
            solid_A_loc = solid_A_loc - c_hole - csink
            a_m4_world.append((mx, my))

    # Panel B (Back Panel, removable, outer face at Y=0, Z in [0, z_b_top])
    solid_B_loc, mat_B, len_B = build_cross_panel_local(
        "B",
        poly_B_yz,
        (0.0, 0.0),
        (0.0, z_b_top),
        (X_LEFT_IN + REMOVABLE_CLEARANCE, X_RIGHT_IN - REMOVABLE_CLEARANCE),
        tenon_fracs=None,
        flip_normal=True,
    )
    mat_B_inv = np.linalg.inv(mat_B)
    # Functional cutouts on Back Panel B: upper vent slots + bottom-center power cord notch
    if BACK_VENT_ENABLED:
        # 2 columns x 7 rows of rounded horizontal slots in upper half (Z in [355, 495])
        vent_polys = []
        for col_x in [-95.0, +95.0]:
            for row_i in range(7):
                vz_w = 355.0 + row_i * 22.0
                pt_loc = transform_points(mat_B_inv, np.array([[col_x, 0.0, vz_w]]))[0]
                vent_polys.append(stadium_slot(pt_loc[0], pt_loc[1], 76.0, 7.0, horizontal=True))
        # Bottom-center power cord exit arch at X=0, Z in [0, 24], width 26 mm
        pt_pwr_bot = transform_points(mat_B_inv, np.array([[0.0, 0.0, 0.0]]))[0]
        pt_pwr_top = transform_points(mat_B_inv, np.array([[0.0, 0.0, 12.0]]))[0]
        y_lo = min(pt_pwr_bot[1], pt_pwr_top[1])
        y_hi = max(pt_pwr_bot[1], pt_pwr_top[1])
        # Build arch extending safely across Z=0 edge
        pwr_rect = box(-13.0, y_lo - 10.0, 13.0, pt_pwr_top[1])
        pwr_circ = Point_circ = box(-0.01, pt_pwr_top[1] - 0.01, 0.01, pt_pwr_top[1] + 0.01).buffer(13.0, quad_segs=24)
        vent_polys.append(unary_union([pwr_rect, pwr_circ]))
        solid_B_loc = solid_B_loc - extrude_polygon(unary_union(vent_polys), T + 2.0, z0=-1.0)

    # M4 mounting holes on Back Panel B (6 holes matching 3 rear cleats per side)
    B_M4_Z = [110.0, 335.0, 515.0]
    B_M4_X = [X_LEFT_IN + 8.5, X_RIGHT_IN - 8.5]
    for mx in B_M4_X:
        for mz in B_M4_Z:
            pt_loc = transform_points(mat_B_inv, np.array([[mx, 0.0, mz]]))[0]
            c_hole = mf.Manifold.cylinder(T + 2.0, M4_CLEARANCE_DIA / 2.0, circular_segments=32).translate([pt_loc[0], pt_loc[1], -1.0])
            csink = mf.Manifold.cylinder(1.5, M4_CLEARANCE_DIA / 2.0 + 1.5, M4_CLEARANCE_DIA / 2.0, circular_segments=32).translate([pt_loc[0], pt_loc[1], -0.1])
            solid_B_loc = solid_B_loc - c_hole - csink

    # Panel C (Screen Panel, permanent) — tenons strictly inside side_middle & side_top!
    # Length along screen slope ~415 mm: Z in [103.3, 520.3] -> f_mid=(240..425), f_top=(478..505)
    # Specifically: f in [0.33, 0.45], [0.63, 0.75], [0.90, 0.96] -> Z ~ [241..291], [366..416], [478..503]
    solid_C_loc, mat_C, len_C = build_cross_panel_local(
        "C",
        poly_C_yz,
        p_c0,
        p_c1,
        (X_LEFT_IN, X_RIGHT_IN),
        tenon_fracs=[(0.33, 0.45), (0.63, 0.75), (0.90, 0.96)],
        flip_normal=False,
    )
    if SCREEN_CUTOUT_W > 0 and SCREEN_CUTOUT_H > 0:
        # Optional user-enabled monitor cutout centered horizontally and offset from top
        v_top = solid_C_loc.bounding_box()[4]
        vc = v_top - SCREEN_TOP_MARGIN - SCREEN_CUTOUT_H / 2.0
        cut_rect = box(-SCREEN_CUTOUT_W / 2.0, vc - SCREEN_CUTOUT_H / 2.0, SCREEN_CUTOUT_W / 2.0, vc + SCREEN_CUTOUT_H / 2.0)
        solid_C_loc = solid_C_loc - extrude_polygon(cut_rect, T + 2.0, z0=-1.0)

    # Panel D (Front Panel, permanent) — inside side_bottom_front (Z in [0, 115])
    solid_D_loc, mat_D, len_D = build_cross_panel_local(
        "D",
        poly_D_yz,
        p_d0,
        p_d1,
        (X_LEFT_IN, X_RIGHT_IN),
        tenon_fracs=[(0.22, 0.44), (0.58, 0.80)],
        flip_normal=False,
    )

    # Panel E (Floor Panel, permanent) — clears side_bottom split at Y=215!
    p_e0 = (T + REMOVABLE_CLEARANCE, 0.0)
    p_e1 = intersect_lines(l_front_in, horiz(0.0))
    solid_E_loc, mat_E, len_E = build_cross_panel_local(
        "E",
        poly_E_yz,
        p_e0,
        p_e1,
        (X_LEFT_IN, X_RIGHT_IN),
        tenon_fracs=[(0.12, 0.24), (0.36, 0.48), (0.68, 0.80), (0.86, 0.96)],
        flip_normal=False,
    )

    # Panel F (Marquee Top, permanent) — inside side_top
    solid_F_loc, mat_F, len_F = build_cross_panel_local(
        "F",
        poly_F_yz,
        p_f0,
        p_f1,
        (X_LEFT_IN, X_RIGHT_IN),
        tenon_fracs=[(0.15, 0.42), (0.58, 0.85)],
        flip_normal=False,
    )

    # Panel G (Marquee Back, permanent) — inside side_top (Z > 480)
    solid_G_loc, mat_G, len_G = build_cross_panel_local(
        "G",
        poly_G_yz,
        p_g0,
        p_g1,
        (X_LEFT_IN, X_RIGHT_IN),
        tenon_fracs=[(0.15, 0.42), (0.58, 0.82)],
        flip_normal=False,
    )

    # Panel H (Marquee Underside, permanent) + Stereo Speaker Grilles
    solid_H_loc, mat_H, len_H = build_cross_panel_local(
        "H",
        poly_H_yz,
        p_h0,
        p_h1,
        (X_LEFT_IN, X_RIGHT_IN),
        tenon_fracs=[(0.20, 0.80)],
        flip_normal=False,
    )
    if SPEAKER_GRILLE_ENABLED:
        # Center of flat acoustic region in local H coordinates (v centered between bevels)
        hb = solid_H_loc.bounding_box()
        v_h_mid = 0.5 * (hb[1] + hb[4])
        # Actually keep clear of rear screen bevel and front trim I: H length is ~74 mm,
        # outer face is ~70.3 mm, flat clear underside between bevel and Y_I_BACK is ~53 mm.
        # Shift center slightly forward toward outer front edge where underside is fully open:
        v_spk = v_h_mid + 3.0
        spk_cutters = []
        for sx in [-120.0, +120.0]:
            # Concentric / slotted 3D-printable acoustic grille (5 parallel rounded slots, >= 2.2 mm ribs)
            for row_idx, slot_len in enumerate([24.0, 34.0, 38.0, 34.0, 24.0]):
                sy = v_spk + (row_idx - 2) * 6.5
                spk_cutters.append(stadium_slot(sx, sy, slot_len, 3.6, horizontal=True))
            # 4x M3 mounting holes on 42 x 36 mm pattern (fits standard 2" speaker flange cleanly)
            for mx_off in [-21.0, +21.0]:
                for my_off in [-17.0, +17.0]:
                    spk_cutters.append(box(sx + mx_off - 0.01, v_spk + my_off - 0.01, sx + mx_off + 0.01, v_spk + my_off + 0.01).buffer(1.7, quad_segs=16))
        solid_H_loc = solid_H_loc - extrude_polygon(unary_union(spk_cutters), T + 2.0, z0=-1.0)

    # Panel I_bottom & I_top (Marquee backing trim strips, permanent)
    p_ib0 = (Y_I_FRONT, z_ib_bot_f)
    p_ib1 = (Y_I_FRONT, z_ib_top)
    solid_Ib_loc, mat_Ib, len_Ib = build_cross_panel_local(
        "I_bot",
        poly_I_bot_yz,
        p_ib0,
        p_ib1,
        (X_LEFT_IN, X_RIGHT_IN),
        tenon_fracs=[(0.30, 0.78)],
        flip_normal=False,
    )

    p_it0 = (Y_I_FRONT, z_it_bot)
    p_it1 = (Y_I_FRONT, z_it_top_f)
    solid_It_loc, mat_It, len_It = build_cross_panel_local(
        "I_top",
        poly_I_top_yz,
        p_it0,
        p_it1,
        (X_LEFT_IN, X_RIGHT_IN),
        tenon_fracs=[(0.22, 0.70)],
        flip_normal=False,
    )

    # Panel J_left & J_right (25.4 mm wide side trim strips glued to side walls behind Lexan K)
    # J stays entirely inside side_top, sits flush against inner side walls!
    p_j0 = (Y_I_FRONT, z_j_bot)
    p_j1 = (Y_I_FRONT, z_j_top)
    solid_Jl_loc, mat_Jl, len_Jl = build_cross_panel_local(
        "J_left",
        poly_J_yz,
        p_j0,
        p_j1,
        (X_LEFT_IN, X_LEFT_IN + 25.4),
        tenon_fracs=None,
        flip_normal=False,
    )
    solid_Jr_loc, mat_Jr, len_Jr = build_cross_panel_local(
        "J_right",
        poly_J_yz,
        p_j0,
        p_j1,
        (X_RIGHT_IN - 25.4, X_RIGHT_IN),
        tenon_fracs=None,
        flip_normal=False,
    )

    # Panel K (Optional 3.0 mm printable marquee face, sized to fit 3.4 mm pocket)
    p_k0 = (Y_K_BACK + PRINTABLE_K_THICKNESS, z_k_bot)
    p_k1 = (Y_K_BACK + PRINTABLE_K_THICKNESS, z_k_top)
    solid_K_loc, mat_K, len_K = build_cross_panel_local(
        "K",
        poly_K_yz,
        p_k0,
        p_k1,
        (X_LEFT_IN + REMOVABLE_CLEARANCE, X_RIGHT_IN - REMOVABLE_CLEARANCE),
        tenon_fracs=None,
        flip_normal=False,
    )

    # -------------------------------------------------------------------------
    # 2. Build Left & Right Side Panels with blind mortises + integrated ledges
    # -------------------------------------------------------------------------
    def build_side_panel_world(is_right: bool) -> mf.Manifold:
        if not is_right:
            x0, x_in = X_LEFT_OUT, X_LEFT_IN
            mortises = all_mortises_left
        else:
            x0, x_in = X_RIGHT_IN, X_RIGHT_IN
            mortises = all_mortises_right

        # Extrude side profile along X:
        # In extrude_polygon(poly_yz, T, z0=x0), (Y, Z) maps to (x, y) and X is z.
        # Map via permutation (Y, Z, X) -> (X, Y, Z):
        perm_yzx = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=np.float64)
        base_yzx = extrude_polygon(side_poly, T, z0=x0)
        panel_w = transform_manifold(base_yzx, perm_yzx)

        # Add integrated Control Panel A support ledge (16 mm inward, Z in [99.3, Z_CTRL_BOT], Y in [242, 392])
        # plus 4.4 mm M4 holes and underside captive M4 hex nut pockets!
        ledge_x0 = x_in if not is_right else x_in - 16.0
        ledge_x1 = x_in + 16.0 if not is_right else x_in
        # Overlap 2 mm into side panel wall for seamless boolean union
        ov_x0 = ledge_x0 - 2.0 if not is_right else ledge_x0
        ov_x1 = ledge_x1 if not is_right else ledge_x1 + 2.0
        ledge_yz = box(242.0, Z_CTRL_BOT - 16.0, 392.0, Z_CTRL_BOT)
        ledge_w = transform_manifold(extrude_polygon(ledge_yz, ov_x1 - ov_x0, z0=ov_x0), perm_yzx)

        # Add 3 vertical Back Panel B stop cleats (Y in [12.7, 28.7], 16 mm inward)
        cleats_w = []
        for cz0, cz1 in [(40.0, 180.0), (240.0, 430.0), (480.0, 550.0)]:
            c_yz = box(T, cz0, T + 16.0, cz1)
            cleats_w.append(transform_manifold(extrude_polygon(c_yz, ov_x1 - ov_x0, z0=ov_x0), perm_yzx))

        panel_w = panel_w + ledge_w
        for cw in cleats_w:
            panel_w = panel_w + cw

        # Cut M4 clearance holes + captive hex nut pockets on Control Ledge
        mx_hole = (X_LEFT_IN + 8.5) if not is_right else (X_RIGHT_IN - 8.5)
        for my in A_M4_Y:
            c_hole = mf.Manifold.cylinder(20.0, M4_CLEARANCE_DIA / 2.0, circular_segments=32).translate([mx_hole, my, Z_CTRL_BOT - 18.0])
            nut_p = extrude_polygon(hex_nut_polygon(mx_hole, my, M4_NUT_AF), M4_NUT_DEPTH + 0.5, z0=Z_CTRL_BOT - 16.0 - 0.5)
            panel_w = panel_w - c_hole - nut_p

        # Cut M4 clearance holes + captive hex nut pockets on Rear Cleats
        for mz in B_M4_Z:
            # Cylinder along Y from Y=T-1 to Y=T+18
            c_hole = mf.Manifold.cylinder(20.0, M4_CLEARANCE_DIA / 2.0, circular_segments=32).rotate([-90, 0, 0]).translate([mx_hole, T - 1.0, mz])
            # Hex nut pocket on front side of cleat (Y in [T + 16 - M4_NUT_DEPTH, T + 16 + 0.5])
            nut_xy = hex_nut_polygon(mx_hole, mz, M4_NUT_AF)
            nut_3d = extrude_polygon(nut_xy, M4_NUT_DEPTH + 0.5, z0=0.0).rotate([-90, 0, 0]).translate([0.0, T + 16.0 - M4_NUT_DEPTH, 0.0])
            # Note: rotate([-90,0,0]) maps (x, y, z) -> (x, z, -y), wait: let's check sign!
            # rotate_x(-90): y' = z, z' = -y! So pass (mx_hole, -mz) in 2D!
            nut_2d = hex_nut_polygon(mx_hole, -mz, M4_NUT_AF)
            nut_3d = extrude_polygon(nut_2d, M4_NUT_DEPTH + 0.5, z0=T + 16.0 - M4_NUT_DEPTH).rotate([-90, 0, 0])
            #Wait: after rotate_x(-90), z0 becomes y0! Let's verify cleanly:
            # rotate_x(-90) sends (x, y, z) -> (x, z, -y). So z in [a, b] becomes y in [a, b], and y=-mz becomes z=+mz!
            panel_w = panel_w - c_hole - nut_3d

        # Subtract blind mortise pockets
        for mp in mortises:
            panel_w = panel_w - mp

        return panel_w

    side_left_w = build_side_panel_world(is_right=False)
    side_right_w = build_side_panel_world(is_right=True)

    # Map Left & Right Side Panels into local print frames (outer show face on w=0, inner pockets facing +w):
    # Left: origin=(X_LEFT_OUT, 0, 0), u=(0,1,0) [Y], v=(0,0,1) [Z], w=(1,0,0) [+X] -> det=+1!
    mat_SL = make_rigid_frame(
        np.array([X_LEFT_OUT, 0.0, 0.0]),
        np.array([0.0, 1.0, 0.0]),
        np.array([0.0, 0.0, 1.0]),
        np.array([1.0, 0.0, 0.0]),
    )
    # Right: origin=(X_RIGHT_OUT, 450, 0), u=(0,-1,0) [-Y], v=(0,0,1) [Z], w=(-1,0,0) [-X] -> det=+1!
    # Wait: using u=(0,-1,0) puts Right side profile mirrored in U (exact symmetrical opposite on build plate!).
    mat_SR = make_rigid_frame(
        np.array([X_RIGHT_OUT, 450.0, 0.0]),
        np.array([0.0, -1.0, 0.0]),
        np.array([0.0, 0.0, 1.0]),
        np.array([-1.0, 0.0, 0.0]),
    )
    side_left_loc = transform_manifold(side_left_w, np.linalg.inv(mat_SL))
    side_right_loc = transform_manifold(side_right_w, np.linalg.inv(mat_SR))

    # -------------------------------------------------------------------------
    # 3. Split Panels into <= 325 mm Interlocking Puzzle Tiles + Debossed Inside Codes
    # -------------------------------------------------------------------------
    tiles: list[dict] = []

    LABEL_SPECS: dict[str, tuple[str, str, float, float, float, float, tuple[float, float] | None]] = {
        # name -> (code, engraved_text, char_h, stroke_w, angle_deg, depth, pos_override)
        "01_side_left_bottom_rear": ("SL1", "SL1^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "02_side_left_bottom_front": ("SL2", "SL2^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "03_side_left_middle": ("SL3", "SL3^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "04_side_left_top": ("SL4", "SL4^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "05_side_right_bottom_rear": ("SR1", "SR1^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "06_side_right_bottom_front": ("SR2", "SR2^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "07_side_right_middle": ("SR3", "SR3^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "08_side_right_top": ("SR4", "SR4^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "09_panel_A_control_left": ("A1", "A1", 14.0, 1.7, 0.0, LABEL_DEPTH, None),
        "10_panel_A_control_right": ("A2", "A2", 14.0, 1.7, 0.0, LABEL_DEPTH, None),
        "11_panel_B_back_bottom_left": ("B1", "B1^", 18.0, 2.0, 180.0, LABEL_DEPTH, None),
        "12_panel_B_back_bottom_right": ("B2", "B2^", 18.0, 2.0, 180.0, LABEL_DEPTH, None),
        "13_panel_B_back_top_left": ("B3", "B3^", 15.0, 1.8, 180.0, LABEL_DEPTH, (115.0, 26.0)),
        "14_panel_B_back_top_right": ("B4", "B4^", 15.0, 1.8, 180.0, LABEL_DEPTH, (110.0, 26.0)),
        "15_panel_C_screen_bottom_left": ("C1", "C1^", 18.0, 2.0, 0.0, LABEL_DEPTH, (52.0, 50.0)),
        "16_panel_C_screen_bottom_right": ("C2", "C2^", 18.0, 2.0, 0.0, LABEL_DEPTH, (175.0, 50.0)),
        "17_panel_C_screen_top_left": ("C3", "C3^", 18.0, 2.0, 0.0, LABEL_DEPTH, (52.0, 168.0)),
        "18_panel_C_screen_top_right": ("C4", "C4^", 18.0, 2.0, 0.0, LABEL_DEPTH, (175.0, 168.0)),
        "19_panel_D_front_left": ("D1", "D1^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "20_panel_D_front_right": ("D2", "D2^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "21_panel_E_floor_rear_left": ("E1", "E1^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "22_panel_E_floor_rear_right": ("E2", "E2^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "23_panel_E_floor_front_left": ("E3", "E3^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "24_panel_E_floor_front_right": ("E4", "E4^", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "25_panel_F_marquee_top_left": ("F1", "F1", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "26_panel_F_marquee_top_right": ("F2", "F2", 18.0, 2.0, 0.0, LABEL_DEPTH, None),
        "27_panel_G_marquee_back_left": ("G1", "G1^", 18.0, 2.0, 180.0, LABEL_DEPTH, None),
        "28_panel_G_marquee_back_right": ("G2", "G2^", 18.0, 2.0, 180.0, LABEL_DEPTH, None),
        "29_panel_H_marquee_bottom_left": ("H1", "H1", 13.0, 1.6, 0.0, LABEL_DEPTH, (178.0, 37.0)),
        "30_panel_H_marquee_bottom_right": ("H2", "H2", 13.0, 1.6, 0.0, LABEL_DEPTH, (52.0, 37.0)),
        "31_panel_I_marquee_trim_bottom_left": ("IB1", "IB1", 10.0, 1.3, 0.0, LABEL_DEPTH, None),
        "32_panel_I_marquee_trim_bottom_right": ("IB2", "IB2", 10.0, 1.3, 0.0, LABEL_DEPTH, None),
        "33_panel_I_marquee_trim_top_left": ("IT1", "IT1", 10.0, 1.3, 0.0, LABEL_DEPTH, None),
        "34_panel_I_marquee_trim_top_right": ("IT2", "IT2", 10.0, 1.3, 0.0, LABEL_DEPTH, None),
        "35_panel_J_marquee_trim_side_left": ("JL", "JL", 10.0, 1.3, 90.0, LABEL_DEPTH, (12.7, 29.1)),
        "36_panel_J_marquee_trim_side_right": ("JR", "JR", 10.0, 1.3, 90.0, LABEL_DEPTH, (12.7, 29.1)),
        "37_panel_K_marquee_face_left": ("K1", "K1^", 11.0, 1.4, 0.0, LABEL_DEPTH_THIN, (110.0, 90.0)),
        "38_panel_K_marquee_face_right": ("K2", "K2^", 11.0, 1.4, 0.0, LABEL_DEPTH_THIN, (110.0, 90.0)),
    }

    def find_safe_inside_poly(tm_bed: trimesh.Trimesh, z_face: float) -> Polygon:
        """Return the flat XY Shapely polygon of the top inside face (excluding raised ledges/holes)."""
        sec_in = tm_bed.section(plane_origin=[0.0, 0.0, z_face - 0.45], plane_normal=[0.0, 0.0, 1.0])
        polys_in = [Polygon(sec_in.vertices[ent.points][:, :2]).buffer(0) for ent in sec_in.entities if len(ent.points) >= 3]
        u_in = reduce(lambda a, b: a.symmetric_difference(b), polys_in) if polys_in else Polygon()
        sec_up = tm_bed.section(plane_origin=[0.0, 0.0, z_face + 0.45], plane_normal=[0.0, 0.0, 1.0])
        if sec_up is not None:
            polys_up = [Polygon(sec_up.vertices[ent.points][:, :2]).buffer(0) for ent in sec_up.entities if len(ent.points) >= 3]
            if polys_up:
                u_up = reduce(lambda a, b: a.symmetric_difference(b), polys_up)
                u_in = u_in.difference(u_up.buffer(3.0))
        return u_in

    def add_tile(name: str, solid_loc: mf.Manifold, mat_l2w: np.ndarray, panel_id: str, flip_u: bool = False) -> None:
        bb = solid_loc.bounding_box()
        shift = np.array([-bb[0], -bb[1], -bb[2]], dtype=np.float64)
        if abs(bb[2]) > 0.05:
            raise RuntimeError(f"Tile {name} does not sit on Z=0: min_z={bb[2]:.3f}")
        shift[2] = -bb[2]
        solid_bed = solid_loc.translate(shift.tolist())
        mat_shift = np.eye(4)
        mat_shift[:3, 3] = -shift
        mat_tile_l2w = mat_l2w @ mat_shift

        # Deboss inside part code onto Z_face (T = 12.7 mm, or 3.0 mm for K)
        code, text, char_h, stroke_w, ang, depth, pos_ov = LABEL_SPECS[name]
        z_face = PRINTABLE_K_THICKNESS if panel_id == "K" else T
        tm_pre = manifold_to_trimesh(solid_bed)
        safe_poly = find_safe_inside_poly(tm_pre, z_face)
        lbl_proto = make_label_polygon(text, char_h, stroke_w, ang)
        lb = lbl_proto.bounds
        half_r = max(abs(lb[0]), abs(lb[2]), abs(lb[1]), abs(lb[3]))

        if pos_ov is not None:
            cx, cy = pos_ov
            lbl_chk = shp_translate(lbl_proto, xoff=cx, yoff=cy)
            if not lbl_chk.within(safe_poly.buffer(-1.8)):
                raise RuntimeError(f"Override label pos ({cx}, {cy}) for {name} does not fit inside safe zone!")
        else:
            # Erode safe zone by max half-extent + 2.5 mm margin, fallback to half_r * 0.7 if tight
            eroded = safe_poly.buffer(-(half_r + 2.5))
            if eroded.is_empty:
                eroded = safe_poly.buffer(-(0.5 * max(lb[2] - lb[0], lb[3] - lb[1]) + 2.0))
            if eroded.is_empty:
                eroded = safe_poly.buffer(-2.5)
            geoms = list(eroded.geoms) if hasattr(eroded, "geoms") else [eroded]
            best_g = max(geoms, key=lambda g: g.area)
            pt = best_g.representative_point()
            cx, cy = float(pt.x), float(pt.y)
            lbl_chk = shp_translate(lbl_proto, xoff=cx, yoff=cy)
            if not lbl_chk.within(safe_poly.buffer(-1.5)):
                raise RuntimeError(f"Auto label pos ({cx:.1f}, {cy:.1f}) for {name} clipped edge/hole!")

        vol_before = float(solid_bed.volume())
        lbl_cut = make_debossed_label(text, cx, cy, z_face, depth, char_h, stroke_w, ang)
        solid_bed = solid_bed - lbl_cut
        vol_after = float(solid_bed.volume())
        if vol_before - vol_after < 5.0:
            raise RuntimeError(f"Deboss label on {name} removed too little volume ({vol_before - vol_after:.2f} mm^3)")

        out_path = STL_DIR / f"{name}.stl"
        tm = manifold_to_trimesh(solid_bed)
        tm.export(str(out_path))

        bb2 = solid_bed.bounding_box()
        dims = [bb2[3] - bb2[0], bb2[4] - bb2[1], bb2[5] - bb2[2]]
        tiles.append({
            "name": name,
            "code": code,
            "engraved_text": text,
            "label_pos_bed": [round(cx, 2), round(cy, 2)],
            "panel": panel_id,
            "stl_path": str(out_path).replace("\\", "/"),
            "dims_mm": [round(float(d), 2) for d in dims],
            "volume_cm3": round(float(solid_bed.volume() / 1000.0), 2),
            "mat_l2w": mat_tile_l2w.tolist(),
        })

    # Helper to split Left/Right Side Panels identically in World (Y, Z) coords -> mapped to local!
    # Left Side: u=Y, v=Z. Right Side: u=450-Y, v=Z.
    # Split 1: Horizontal at Z = SIDE_SPLIT_Z1 (210 mm), tabs at Y=65, Y=140
    sl_bot, sl_midtop = split_solid_with_puzzle_seam(side_left_loc, T, SIDE_SPLIT_Z1, "y", [65.0, 140.0], STD_TAB)
    sl_mid, sl_top = split_solid_with_puzzle_seam(sl_midtop, T, SIDE_SPLIT_Z2, "y", [48.0, 82.0], STD_TAB)
    sl_bot_rear, sl_bot_front = split_solid_with_puzzle_seam(sl_bot, T, SIDE_SPLIT_Y_BOT, "x", [75.0, 150.0], STD_TAB)

    add_tile("01_side_left_bottom_rear", sl_bot_rear, mat_SL, "Side_L")
    add_tile("02_side_left_bottom_front", sl_bot_front, mat_SL, "Side_L")
    add_tile("03_side_left_middle", sl_mid, mat_SL, "Side_L")
    add_tile("04_side_left_top", sl_top, mat_SL, "Side_L")

    # Right side (remember u = 450 - Y, so Y=65,140 -> u=385,310; Y=215 -> u=235)
    sr_bot, sr_midtop = split_solid_with_puzzle_seam(side_right_loc, T, SIDE_SPLIT_Z1, "y", [450.0 - 140.0, 450.0 - 65.0], STD_TAB)
    sr_mid, sr_top = split_solid_with_puzzle_seam(sr_midtop, T, SIDE_SPLIT_Z2, "y", [450.0 - 82.0, 450.0 - 48.0], STD_TAB)
    sr_bot_front, sr_bot_rear = split_solid_with_puzzle_seam(sr_bot, T, 450.0 - SIDE_SPLIT_Y_BOT, "x", [75.0, 150.0], STD_TAB)

    add_tile("05_side_right_bottom_rear", sr_bot_rear, mat_SR, "Side_R")
    add_tile("06_side_right_bottom_front", sr_bot_front, mat_SR, "Side_R")
    add_tile("07_side_right_middle", sr_mid, mat_SR, "Side_R")
    add_tile("08_side_right_top", sr_top, mat_SR, "Side_R")

    # Control Panel A (split at X=0; tabs strictly in empty middle-front gap clear of all buttons!)
    pt_a_t1 = transform_points(mat_A_inv, np.array([[0.0, 325.0, Z_CTRL_TOP]]))[0][1]
    pt_a_t2 = transform_points(mat_A_inv, np.array([[0.0, 365.0, Z_CTRL_TOP]]))[0][1]
    a_left, a_right = split_solid_with_puzzle_seam(solid_A_loc, T, 0.0, "x", sorted([pt_a_t1, pt_a_t2]), STD_TAB)
    add_tile("09_panel_A_control_left", a_left, mat_A, "A")
    add_tile("10_panel_A_control_right", a_right, mat_A, "A")

    # Back Panel B (2x2 split at Z=BACK_SPLIT_Z and X=0; clears vent slots, cleats, power notch)
    pt_b_cut = transform_points(mat_B_inv, np.array([[0.0, 0.0, BACK_SPLIT_Z]]))[0][1]
    # Note: in mat_B, v runs from Z_top down to Z=0 or Z=0 up to Z_top — check bounds!
    bb_B = solid_B_loc.bounding_box()
    v_b_mid = pt_b_cut
    # Bottom half Z in [0, 285], top half Z in [285, 568.8]
    # Check which direction mat_B maps v:
    pt_b_z100 = transform_points(mat_B_inv, np.array([[0.0, 0.0, 100.0]]))[0][1]
    pt_b_z450 = transform_points(mat_B_inv, np.array([[0.0, 0.0, 450.0]]))[0][1]
    b_h1, b_h2 = split_solid_with_puzzle_seam(solid_B_loc, T, v_b_mid, "y", [-135.0, 135.0], STD_TAB)
    if pt_b_z100 < v_b_mid:
        b_bot, b_top = b_h1, b_h2
    else:
        b_top, b_bot = b_h1, b_h2

    # Tabs on vertical X=0 split: clear of power notch (Z < 45), clear of BACK_SPLIT_Z (285), clear of vents
    pt_b_t1 = transform_points(mat_B_inv, np.array([[0.0, 0.0, 105.0]]))[0][1]
    pt_b_t2 = transform_points(mat_B_inv, np.array([[0.0, 0.0, 210.0]]))[0][1]
    pt_b_t3 = transform_points(mat_B_inv, np.array([[0.0, 0.0, 355.0]]))[0][1]
    pt_b_t4 = transform_points(mat_B_inv, np.array([[0.0, 0.0, 475.0]]))[0][1]
    b_bl, b_br = split_solid_with_puzzle_seam(b_bot, T, 0.0, "x", sorted([pt_b_t1, pt_b_t2]), STD_TAB)
    b_tl, b_tr = split_solid_with_puzzle_seam(b_top, T, 0.0, "x", sorted([pt_b_t3, pt_b_t4]), STD_TAB)
    add_tile("11_panel_B_back_bottom_left", b_bl, mat_B, "B")
    add_tile("12_panel_B_back_bottom_right", b_br, mat_B, "B")
    add_tile("13_panel_B_back_top_left", b_tl, mat_B, "B")
    add_tile("14_panel_B_back_top_right", b_tr, mat_B, "B")

    # Screen Panel C (2x2 split at v_mid and X=0)
    bb_C = solid_C_loc.bounding_box()
    vc_mid = 0.5 * (bb_C[1] + bb_C[4])
    c_bot, c_top = split_solid_with_puzzle_seam(solid_C_loc, T, vc_mid, "y", [-135.0, 135.0], STD_TAB)
    c_bl, c_br = split_solid_with_puzzle_seam(c_bot, T, 0.0, "x", [bb_C[1] + 70.0, vc_mid - 55.0], STD_TAB)
    c_tl, c_tr = split_solid_with_puzzle_seam(c_top, T, 0.0, "x", [vc_mid + 55.0, bb_C[4] - 70.0], STD_TAB)
    add_tile("15_panel_C_screen_bottom_left", c_bl, mat_C, "C")
    add_tile("16_panel_C_screen_bottom_right", c_br, mat_C, "C")
    add_tile("17_panel_C_screen_top_left", c_tl, mat_C, "C")
    add_tile("18_panel_C_screen_top_right", c_tr, mat_C, "C")

    # Front Panel D (2 tiles at X=0)
    bb_D = solid_D_loc.bounding_box()
    d_l, d_r = split_solid_with_puzzle_seam(solid_D_loc, T, 0.0, "x", [bb_D[1] + 35.0, bb_D[4] - 35.0], STD_TAB)
    add_tile("19_panel_D_front_left", d_l, mat_D, "D")
    add_tile("20_panel_D_front_right", d_r, mat_D, "D")

    # Floor Panel E (2x2 split at v_mid and X=0)
    bb_E = solid_E_loc.bounding_box()
    ve_mid = 0.5 * (bb_E[1] + bb_E[4])
    e_rear, e_front = split_solid_with_puzzle_seam(solid_E_loc, T, ve_mid, "y", [-135.0, 135.0], STD_TAB)
    e_rl, e_rr = split_solid_with_puzzle_seam(e_rear, T, 0.0, "x", [bb_E[1] + 60.0, ve_mid - 48.0], STD_TAB)
    e_fl, e_fr = split_solid_with_puzzle_seam(e_front, T, 0.0, "x", [ve_mid + 48.0, bb_E[4] - 60.0], STD_TAB)
    add_tile("21_panel_E_floor_rear_left", e_rl, mat_E, "E")
    add_tile("22_panel_E_floor_rear_right", e_rr, mat_E, "E")
    add_tile("23_panel_E_floor_front_left", e_fl, mat_E, "E")
    add_tile("24_panel_E_floor_front_right", e_fr, mat_E, "E")

    # Marquee Top F (2 tiles at X=0)
    bb_F = solid_F_loc.bounding_box()
    f_l, f_r = split_solid_with_puzzle_seam(solid_F_loc, T, 0.0, "x", [bb_F[1] + 38.0, bb_F[4] - 38.0], STD_TAB)
    add_tile("25_panel_F_marquee_top_left", f_l, mat_F, "F")
    add_tile("26_panel_F_marquee_top_right", f_r, mat_F, "F")

    # Marquee Back G (2 tiles at X=0)
    bb_G = solid_G_loc.bounding_box()
    g_l, g_r = split_solid_with_puzzle_seam(solid_G_loc, T, 0.0, "x", [bb_G[1] + 42.0, bb_G[4] - 42.0], STD_TAB)
    add_tile("27_panel_G_marquee_back_left", g_l, mat_G, "G")
    add_tile("28_panel_G_marquee_back_right", g_r, mat_G, "G")

    # Marquee Underside H (2 tiles at X=0, SMALL_TAB centered clear of bevels & speakers)
    bb_H = solid_H_loc.bounding_box()
    vh_mid = 0.5 * (bb_H[1] + bb_H[4])
    h_l, h_r = split_solid_with_puzzle_seam(solid_H_loc, T, 0.0, "x", [vh_mid + 2.0], SMALL_TAB)
    add_tile("29_panel_H_marquee_bottom_left", h_l, mat_H, "H")
    add_tile("30_panel_H_marquee_bottom_right", h_r, mat_H, "H")

    # Marquee Trim I_bottom & I_top (2 tiles each at X=0, SMALL_TAB centered)
    bb_Ib = solid_Ib_loc.bounding_box()
    ib_l, ib_r = split_solid_with_puzzle_seam(solid_Ib_loc, T, 0.0, "x", [0.5 * (bb_Ib[1] + bb_Ib[4])], SMALL_TAB)
    add_tile("31_panel_I_marquee_trim_bottom_left", ib_l, mat_Ib, "I_bot")
    add_tile("32_panel_I_marquee_trim_bottom_right", ib_r, mat_Ib, "I_bot")

    bb_It = solid_It_loc.bounding_box()
    it_l, it_r = split_solid_with_puzzle_seam(solid_It_loc, T, 0.0, "x", [0.5 * (bb_It[1] + bb_It[4])], SMALL_TAB)
    add_tile("33_panel_I_marquee_trim_top_left", it_l, mat_It, "I_top")
    add_tile("34_panel_I_marquee_trim_top_right", it_r, mat_It, "I_top")

    # Marquee Side Trim J_left & J_right (small 25.4 x 50 mm strips — single piece each!)
    add_tile("35_panel_J_marquee_trim_side_left", solid_Jl_loc, mat_Jl, "J_left")
    add_tile("36_panel_J_marquee_trim_side_right", solid_Jr_loc, mat_Jr, "J_right")

    # Optional Printable 3.0 mm Marquee Face K (2 tiles at X=0)
    bb_K = solid_K_loc.bounding_box()
    vk_mid = 0.5 * (bb_K[1] + bb_K[4])
    k_l, k_r = split_solid_with_puzzle_seam(
        solid_K_loc,
        PRINTABLE_K_THICKNESS,
        0.0,
        "x",
        [vk_mid - 22.0, vk_mid + 22.0],
        THIN_K_TAB,
        glue_depth=0.0,
    )
    add_tile("37_panel_K_marquee_face_left", k_l, mat_K, "K")
    add_tile("38_panel_K_marquee_face_right", k_r, mat_K, "K")

    # -------------------------------------------------------------------------
    # 4. Generate 00_fit_test_coupon.stl (4 flat test pieces on one small bed)
    # -------------------------------------------------------------------------
    coupon_plate = extrude_polygon(box(0.0, 0.0, 80.0, 50.0), T)
    c_male, c_fem = split_solid_with_puzzle_seam(coupon_plate, T, 40.0, "x", [25.0], STD_TAB)
    c_male_bed = c_male.translate([0.0, 0.0, 0.0])
    c_fem_bed = c_fem.translate([32.0, 0.0, 0.0])  # Spaced cleanly on bed

    # Blind mortise-and-tenon test pair (using exact same 45-deg self-supporting specs!)
    mort_block = extrude_polygon(box(0.0, 0.0, 56.0, 38.0), T)
    pocket_2d = box(
        28.0 - 14.0 - FIT_CLEARANCE,
        19.0 - TENON_THICK / 2.0 - FIT_CLEARANCE,
        28.0 + 14.0 + FIT_CLEARANCE,
        19.0 + TENON_THICK / 2.0 + FIT_CLEARANCE,
    )
    pocket_mouth = box(
        28.0 - 14.0 - FIT_CLEARANCE - 0.35,
        19.0 - TENON_THICK / 2.0 - FIT_CLEARANCE - 0.35,
        28.0 + 14.0 + FIT_CLEARANCE + 0.35,
        19.0 + TENON_THICK / 2.0 + FIT_CLEARANCE + 0.35,
    )
    mort_pocket = extrude_polygon(pocket_2d, MORTISE_DEPTH + 0.5, z0=T - MORTISE_DEPTH) + extrude_polygon(pocket_mouth, 0.5, z0=T - 0.35)
    mort_block = (mort_block - mort_pocket).translate([0.0, 62.0, 0.0])

    # Tenon test tab (prints flat with 45-deg self-supporting underside ramp!)
    tenon_base = extrude_polygon(box(0.0, 0.0, 44.0, 26.0), T)
    yz_tab = Polygon([
        (25.0, TENON_N_BOT),
        (26.0, TENON_N_BOT),
        (26.0 + TENON_DEPTH, TENON_N_BOT + TENON_DEPTH),
        (26.0 + TENON_DEPTH, TENON_N_TOP),
        (25.0, TENON_N_TOP),
    ])
    tenon_tab_raw = extrude_polygon(yz_tab, 28.0, z0=22.0 - 14.0)
    # Recessed top glue pocket on tenon center 52%
    g_pock_yz = box(27.0, TENON_N_TOP - GLUE_CHANNEL_DEPTH, 26.0 + TENON_DEPTH + 0.5, TENON_N_TOP + 0.5)
    tenon_tab_raw = tenon_tab_raw - extrude_polygon(g_pock_yz, 14.5, z0=22.0 - 7.25)
    # Map extrude (y, z, x) -> (x, y, z): col0=(0,1,0), col1=(0,0,1), col2=(1,0,0) -> det=+1!
    mat_tenon_coupon = make_rigid_frame(
        np.array([0.0, 0.0, 0.0]),
        np.array([0.0, 1.0, 0.0]),
        np.array([0.0, 0.0, 1.0]),
        np.array([1.0, 0.0, 0.0]),
    )
    tenon_tab = transform_manifold(tenon_tab_raw, mat_tenon_coupon)
    tenon_block = (tenon_base + tenon_tab).translate([68.0, 62.0, 0.0])

    coupon_solid = c_male_bed + c_fem_bed + mort_block + tenon_block
    # Deboss P1, P2, M1, M2 onto the 4 coupon test blocks!
    coupon_labels = (
        make_debossed_label("P1", 18.0, 25.0, T, LABEL_DEPTH, 9.0, 1.3)
        + make_debossed_label("P2", 94.0, 25.0, T, LABEL_DEPTH, 9.0, 1.3)
        + make_debossed_label("M1", 28.0, 70.0, T, LABEL_DEPTH, 8.0, 1.2)
        + make_debossed_label("M2", 90.0, 75.0, T, LABEL_DEPTH, 8.0, 1.2)
    )
    coupon_solid = coupon_solid - coupon_labels
    coupon_path = STL_DIR / "00_fit_test_coupon.stl"
    manifold_to_trimesh(coupon_solid).export(str(coupon_path))
    cbb = coupon_solid.bounding_box()
    coupon_meta = {
        "name": "00_fit_test_coupon",
        "code": "P1/P2/M1/M2",
        "engraved_text": "P1, P2, M1, M2",
        "panel": "Coupon",
        "stl_path": str(coupon_path).replace("\\", "/"),
        "dims_mm": [round(float(cbb[3] - cbb[0]), 2), round(float(cbb[4] - cbb[1]), 2), round(float(cbb[5] - cbb[2]), 2)],
        "volume_cm3": round(float(coupon_solid.volume() / 1000.0), 2),
        "mat_l2w": None,
    }

    # -------------------------------------------------------------------------
    # 5. Assemble Full 3D Cabinet Preview STL from actual exported tiles!
    # -------------------------------------------------------------------------
    assembled_parts = []
    for t in tiles:
        mesh_bed = trimesh.load_mesh(t["stl_path"])
        mat = np.array(t["mat_l2w"], dtype=np.float64)
        mesh_w = mesh_bed.copy()
        mesh_w.apply_transform(mat)
        assembled_parts.append(mesh_w)
    assembled_mesh = trimesh.util.concatenate(assembled_parts)
    assembled_path = PREVIEW_DIR / "assembled_cabinet.stl"
    assembled_mesh.export(str(assembled_path))

    # Write manifest JSON for verify_stls.py & documentation
    manifest = {
        "params": {
            "W_INT": W_INT,
            "PANEL_T": PANEL_T,
            "FIT_CLEARANCE": FIT_CLEARANCE,
            "GLUE_CHANNEL_DEPTH": GLUE_CHANNEL_DEPTH,
            "TENON_DEPTH": TENON_DEPTH,
            "MORTISE_DEPTH": MORTISE_DEPTH,
            "MAX_TILE_MM": MAX_TILE_MM,
            "BED_LIMIT_MM": BED_LIMIT_MM,
            "UTIL_BTN_DIA": UTIL_BTN_DIA,
            "ACTION_BTN_DIA": ACTION_BTN_DIA,
            "JOYSTICK_HOLE_DIA": JOYSTICK_HOLE_DIA,
        },
        "control_holes_world": ctrl_holes_world,
        "a_m4_world": a_m4_world,
        "b_m4_z": B_M4_Z,
        "tenons": tenon_meta,
        "coupon": coupon_meta,
        "tiles": tiles,
        "assembled_stl": str(assembled_path).replace("\\", "/"),
    }
    (PREVIEW_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Generated {len(tiles) + 1} STLs in {STL_DIR}/ and {assembled_path}")


if __name__ == "__main__":
    build_all()
