# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "trimesh>=4.4.0",
#   "numpy>=1.26.0",
#   "scipy>=1.11.0",
#   "matplotlib>=3.8.0",
# ]
# ///
"""
Generate 12 IKEA-style furniture-manual assembly diagrams directly from the real
exported 3D STL meshes and preview/manifest.json into preview/ikea/.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import proj3d
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import trimesh

PREVIEW_DIR = Path("preview")
IKEA_DIR = PREVIEW_DIR / "ikea"
MANIFEST_PATH = PREVIEW_DIR / "manifest.json"

MUTED_GRAY = "#dce1e7"
HIGHLIGHT_ORANGE = "#e86f2c"
HIGHLIGHT_TEAL = "#2a9d8f"
HIGHLIGHT_BLUE = "#457b9d"
HIGHLIGHT_GOLD = "#e9b44c"
INK = "#1e242b"


def load_tile_meshes(manifest: dict) -> dict[str, dict]:
    """Load bed meshes and world-transformed meshes keyed by part code (e.g. 'SL1')."""
    by_code: dict[str, dict] = {}
    for t in manifest["tiles"]:
        code = t["code"]
        mesh_bed = trimesh.load_mesh(t["stl_path"])
        mat = np.array(t["mat_l2w"], dtype=np.float64)
        mesh_w = mesh_bed.copy()
        mesh_w.apply_transform(mat)
        by_code[code] = {
            "meta": t,
            "bed": mesh_bed,
            "world": mesh_w,
        }
    return by_code


def draw_ikea_header(fig: plt.Figure, step_num: str, title: str, parts: list[str], tools: list[str]) -> None:
    """Draw a clean non-overlapping IKEA-style top banner bar across the figure."""
    ax_hdr = fig.add_axes([0.02, 0.885, 0.96, 0.095])
    ax_hdr.set_xlim(0, 100)
    ax_hdr.set_ylim(0, 10)
    ax_hdr.axis("off")

    ax_hdr.add_patch(patches.FancyBboxPatch(
        (0.2, 0.5), 99.6, 9.0,
        boxstyle="round,pad=0.2,rounding_size=0.8",
        facecolor="#f7f8fa", edgecolor="#cbd2da", linewidth=1.3
    ))
    ax_hdr.add_patch(patches.FancyBboxPatch(
        (1.0, 1.5), 10.8, 7.0,
        boxstyle="round,pad=0.1,rounding_size=0.6",
        facecolor=INK, edgecolor="none"
    ))
    ax_hdr.text(6.4, 5.0, step_num, color="#ffffff", fontsize=11.5, fontweight="bold", ha="center", va="center")

    # Constrain title strictly to left zone (x=13..63)
    ax_hdr.text(13.2, 6.5, title, color=INK, fontsize=11.5, fontweight="bold", ha="left", va="center")

    parts_str = "PARTS: " + " · ".join(parts)
    ax_hdr.text(13.2, 2.7, parts_str, color="#c85315", fontsize=8.8, fontweight="bold", ha="left", va="center")

    if tools:
        tools_str = "TOOLS: " + " | ".join(tools)
        ax_hdr.add_patch(patches.FancyBboxPatch(
            (65.5, 1.6), 33.3, 6.8,
            boxstyle="round,pad=0.1,rounding_size=0.5",
            facecolor="#ffffff", edgecolor="#b8c2cc", linewidth=1.0
        ))
        ax_hdr.text(82.15, 5.0, tools_str, color=INK, fontsize=8.4, fontweight="bold", ha="center", va="center")


def render_3d_scene(
    ax,
    items: list[tuple[trimesh.Trimesh, str, float]],
    elev: float,
    azim: float,
    pad_frac: float = 0.42,
) -> tuple[np.ndarray, float]:
    """Render 100% of triangles cleanly (no dropped faces!) with IKEA-style high-key shading."""
    bounds_list = []
    light = np.array([0.45, 0.35, 0.82])
    light /= np.linalg.norm(light)

    all_tris = []
    all_fcols = []
    for mesh, color, alpha in items:
        verts = mesh.vertices
        faces = mesh.faces
        tris = verts[faces]
        v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
        normals = np.cross(v1 - v0, v2 - v0)
        norms = np.linalg.norm(normals, axis=1, keepdims=True) + 1e-12
        normals = normals / norms
        intensity = 0.60 + 0.40 * np.clip(np.abs(normals @ light), 0.0, 1.0)
        base_rgb = np.array(mcolors.to_rgb(color))
        rgb = np.clip(base_rgb[None, :] * intensity[:, None], 0.0, 1.0)
        rgba = np.column_stack([rgb, np.full(len(rgb), alpha)])
        all_tris.append(tris)
        all_fcols.append(rgba)
        bounds_list.append(mesh.bounds)

    # Single merged Poly3DCollection gives true per-triangle depth sorting across all parts!
    poly = Poly3DCollection(
        np.vstack(all_tris),
        facecolors=np.vstack(all_fcols),
        edgecolors="none",
        zsort="average",
    )
    ax.add_collection3d(poly)

    all_b = np.vstack(bounds_list)
    bmin = all_b.min(axis=0)
    bmax = all_b.max(axis=0)
    center = 0.5 * (bmin + bmax)
    span = max(bmax - bmin) * pad_frac
    ax.set_xlim(center[0] - span, center[0] + span)
    ax.set_ylim(center[1] - span, center[1] + span)
    ax.set_zlim(center[2] - span, center[2] + span)
    ax.set_box_aspect([1, 1, 1])
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    return center, span


def make_overlay_axes(fig: plt.Figure, ax_3d) -> plt.Axes:
    """Create a transparent 2D axes locked over `ax_3d` so badges & arrows never hide behind faces."""
    pos = ax_3d.get_position()
    ax_ov = fig.add_axes(pos, frameon=False)
    ax_ov.set_xlim(0, 1)
    ax_ov.set_ylim(0, 1)
    ax_ov.set_xticks([])
    ax_ov.set_yticks([])
    ax_ov.patch.set_alpha(0.0)
    return ax_ov


def project_3d_to_axes(fig: plt.Figure, ax_3d, ax_ov, pt3: np.ndarray) -> tuple[float, float]:
    """Project a 3D world point onto `ax_ov` normalized [0..1] x [0..1] coordinates."""
    fig.canvas.draw()
    x2, y2, _ = proj3d.proj_transform(pt3[0], pt3[1], pt3[2], ax_3d.get_proj())
    disp = ax_3d.transData.transform((x2, y2))
    inv = ax_ov.transData.inverted()
    ux, uy = inv.transform(disp)
    return float(ux), float(uy)


def draw_overlay_badge(
    fig: plt.Figure, ax_3d, ax_ov, anchor_3d: np.ndarray,
    label_xy_ov: tuple[float, float], text: str, bg: str = "#ffffff"
) -> None:
    """Draw a guaranteed-visible pill badge at `label_xy_ov` pointing to projected `anchor_3d`."""
    ax_x, ax_y = project_3d_to_axes(fig, ax_3d, ax_ov, anchor_3d)
    ax_ov.annotate(
        text,
        xy=(ax_x, ax_y),
        xytext=label_xy_ov,
        ha="center", va="center",
        fontsize=9.5, fontweight="bold", color=INK,
        bbox=dict(boxstyle="round,pad=0.30", facecolor=bg, edgecolor=INK, linewidth=1.3),
        arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.4, shrinkA=2, shrinkB=2),
        zorder=100,
    )
    ax_ov.scatter([ax_x], [ax_y], color=HIGHLIGHT_ORANGE, edgecolors=INK, s=34, zorder=101)


def draw_overlay_arrow_3d(
    fig: plt.Figure, ax_3d, ax_ov, p_start_3d: np.ndarray, p_end_3d: np.ndarray, color: str = "#d62828", lw: float = 2.8
) -> None:
    """Draw a crisp unoccluded 2D arrow connecting projected 3D start and end points."""
    x0, y0 = project_3d_to_axes(fig, ax_3d, ax_ov, p_start_3d)
    x1, y1 = project_3d_to_axes(fig, ax_3d, ax_ov, p_end_3d)
    ax_ov.annotate(
        "", xy=(x1, y1), xytext=(x0, y0),
        arrowprops=dict(arrowstyle="-|>,head_width=0.5,head_length=0.75", color=color, lw=lw),
        zorder=95,
    )


def lay_flat_left_down(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Rotate world cabinet by -90 deg around Y so Left Side sits flat on workbench (Z_bench = X_world + 233.36)."""
    m = mesh.copy()
    rot = trimesh.transformations.rotation_matrix(-math.pi / 2.0, [0, 1, 0])
    m.apply_transform(rot)
    m.apply_translation([710.0, 0.0, 233.3625])
    return m


def plot_2d_outline(ax, mesh: trimesh.Trimesh, z_slice: float, offset_xy: tuple[float, float], color: str, fill_alpha: float = 0.28) -> np.ndarray:
    """Plot clean 2D XY silhouette of a bed-oriented STL at `z_slice` shifted by `offset_xy`."""
    sec = mesh.section(plane_origin=[0, 0, z_slice], plane_normal=[0, 0, 1])
    pts_all = []
    if sec is not None:
        for ent in sec.entities:
            pts = sec.vertices[ent.points][:, :2] + np.array(offset_xy)
            ax.fill(pts[:, 0], pts[:, 1], color=color, alpha=fill_alpha)
            ax.plot(pts[:, 0], pts[:, 1], color=INK, lw=1.15)
            pts_all.append(pts)
    if pts_all:
        cat = np.vstack(pts_all)
        return np.array([0.5 * (cat[:, 0].min() + cat[:, 0].max()), 0.5 * (cat[:, 1].min() + cat[:, 1].max())])
    b = mesh.bounds
    return np.array([offset_xy[0] + 0.5 * (b[0][0] + b[1][0]), offset_xy[1] + 0.5 * (b[0][1] + b[1][1])])


def draw_2d_arrow(ax, p0: tuple[float, float], p1: tuple[float, float], color: str = "#d62828") -> None:
    ax.annotate(
        "", xy=p1, xytext=p0,
        arrowprops=dict(arrowstyle="-|>,head_width=0.45,head_length=0.65", color=color, lw=2.2),
        zorder=20
    )


def draw_2d_badge(ax, xy: tuple[float, float], code: str, bg: str = "#ffffff") -> None:
    ax.text(
        xy[0], xy[1], code, fontsize=8.8, fontweight="bold", color=INK, ha="center", va="center",
        bbox=dict(boxstyle="round,pad=0.22", facecolor=bg, edgecolor=INK, linewidth=1.1),
        zorder=25
    )


# =============================================================================
# STEP 00: PARTS INVENTORY
# =============================================================================
def gen_step_00(by_code: dict[str, dict]) -> None:
    fig, axes = plt.subplots(5, 8, figsize=(18, 12.2), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    plt.subplots_adjust(left=0.02, right=0.98, top=0.86, bottom=0.03, wspace=0.14, hspace=0.34)
    draw_ikea_header(
        fig, "PARTS",
        "Complete 38-Piece Parts Inventory",
        ["SL1–SL4", "SR1–SR4", "A1–A2", "B1–B4", "C1–C4", "D1–D2", "E1–E4", "F1–K2"],
        ["Verify engraved inside code"],
    )
    order = [
        "SL1", "SL2", "SL3", "SL4", "SR1", "SR2", "SR3", "SR4",
        "A1", "A2", "B1", "B2", "B3", "B4", "C1", "C2",
        "C3", "C4", "D1", "D2", "E1", "E2", "E3", "E4",
        "F1", "F2", "G1", "G2", "H1", "H2", "IB1", "IB2",
        "IT1", "IT2", "JL", "JR", "K1", "K2",
    ]
    p_cols = {
        "Side_L": "#e86f2c", "Side_R": "#f4a261", "A": "#e76f51", "B": "#2a9d8f",
        "C": "#457b9d", "D": "#d4a373", "E": "#bc6c25", "F": "#e9c46a",
        "G": "#9c6644", "H": "#606c38", "I_bot": "#588157", "I_top": "#588157",
        "J_left": "#3d5a80", "J_right": "#3d5a80", "K": "#8ecae6",
    }
    axes_flat = axes.ravel()
    for i, code in enumerate(order):
        ax = axes_flat[i]
        info = by_code[code]
        t = info["meta"]
        col = p_cols.get(t["panel"], "#999999")
        z_s = 1.5 if t["panel"] == "K" else 2.0
        plot_2d_outline(ax, info["bed"], z_s, (0.0, 0.0), col, fill_alpha=0.35)
        dx, dy, dz = t["dims_mm"]
        span = max(dx, dy) * 0.62
        cx, cy = dx / 2.0, dy / 2.0
        ax.set_xlim(cx - span, cx + span)
        ax.set_ylim(cy - span, cy + span)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color("#d0d7de")
        ax.set_title(f"{code}  ({dx:.0f}×{dy:.0f} mm)", fontsize=8.5, fontweight="bold", color=INK, pad=3)

    for j in range(len(order), len(axes_flat)):
        axes_flat[j].axis("off")
    fig.savefig(IKEA_DIR / "step_00_parts_index.png")
    plt.close(fig)


# =============================================================================
# STEP 01: SIDE PANELS FLAT ASSEMBLY (SL1-SL4 & SR1-SR4)
# =============================================================================
def gen_step_01(by_code: dict[str, dict]) -> None:
    fig = plt.figure(figsize=(14, 8.8), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    draw_ikea_header(
        fig, "STEP 1",
        "Assemble Side Panels (SL & SR) Flat on Table",
        ["SL1–SL4", "SR1–SR4"],
        ["Glue (middle groove)", "Rubber Mallet"],
    )
    ax1 = fig.add_axes([0.03, 0.04, 0.46, 0.81])
    ax2 = fig.add_axes([0.51, 0.04, 0.46, 0.81])

    for ax, codes, side_title, col, mirror in [
        (ax1, ["SL1", "SL2", "SL3", "SL4"], "LEFT SIDE PANEL (Inside Pockets UP)", HIGHLIGHT_ORANGE, False),
        (ax2, ["SR1", "SR2", "SR3", "SR4"], "RIGHT SIDE PANEL (Inside Pockets UP)", HIGHLIGHT_TEAL, True),
    ]:
        x_slice = -227.0 if not mirror else 227.0
        exp = {
            codes[0]: (-30.0 if not mirror else 30.0, 0.0),
            codes[1]: (30.0 if not mirror else -30.0, 0.0),
            codes[2]: (0.0, 52.0),
            codes[3]: (0.0, 104.0),
        }
        for c in codes:
            mw = by_code[c]["world"]
            sec = mw.section(plane_origin=[x_slice, 0, 0], plane_normal=[1, 0, 0])
            pts_list = []
            for ent in sec.entities:
                pts = sec.vertices[ent.points]
                py = pts[:, 1] if not mirror else (450.0 - pts[:, 1])
                pz = pts[:, 2]
                px_e = py + exp[c][0]
                pz_e = pz + exp[c][1]
                ax.fill(px_e, pz_e, color=col, alpha=0.30)
                ax.plot(px_e, pz_e, color=INK, lw=1.2)
                pts_list.append(np.column_stack([px_e, pz_e]))
            cat = np.vstack(pts_list)
            cx, cz = 0.5 * (cat[:, 0].min() + cat[:, 0].max()), 0.5 * (cat[:, 1].min() + cat[:, 1].max())
            draw_2d_badge(ax, (cx, cz), c)

        if not mirror:
            draw_2d_arrow(ax, (240, 105), (192, 105))
            draw_2d_arrow(ax, (105, 255), (105, 212))
            draw_2d_arrow(ax, (85, 510), (85, 466))
            ax.set_xlim(-60, 500)
        else:
            draw_2d_arrow(ax, (210, 105), (258, 105))
            draw_2d_arrow(ax, (345, 255), (345, 212))
            draw_2d_arrow(ax, (365, 510), (365, 466))
            ax.set_xlim(-50, 510)
        ax.set_ylim(-30, 845)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(side_title, fontsize=11, fontweight="bold", color=INK)

    fig.savefig(IKEA_DIR / "step_01_side_panels.png")
    plt.close(fig)


# =============================================================================
# STEP 02: ALL 2-PIECE FLAT SUB-ASSEMBLIES
# =============================================================================
def gen_step_02(by_code: dict[str, dict]) -> None:
    fig, axes = plt.subplots(2, 4, figsize=(16, 8.6), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    plt.subplots_adjust(left=0.03, right=0.97, top=0.84, bottom=0.04, wspace=0.14, hspace=0.22)
    draw_ikea_header(
        fig, "STEP 2",
        "Glue 2-Piece Panels Flat (Show Face DOWN)",
        ["A1+A2", "D1+D2", "F1+F2", "G1+G2", "H1+H2", "IB", "IT", "K"],
        ["Glue", "Tape", "Flat Weights"],
    )
    pairs = [
        ("A1", "A2", "Control Panel (A)\nKEEP SEPARATE!", HIGHLIGHT_ORANGE),
        ("D1", "D2", "Front Panel (D)", "#d4a373"),
        ("F1", "F2", "Marquee Top (F)", "#e9c46a"),
        ("G1", "G2", "Marquee Back (G)", "#9c6644"),
        ("H1", "H2", "Marquee Bottom (H)", "#606c38"),
        ("IB1", "IB2", "Marquee Trim Bot (IB)", "#588157"),
        ("IT1", "IT2", "Marquee Trim Top (IT)", "#588157"),
        ("K1", "K2", "Marquee Face (K)\n(Skip if using Lexan)", "#8ecae6"),
    ]
    for ax, (c1, c2, lbl, col) in zip(axes.ravel(), pairs):
        m1, m2 = by_code[c1]["bed"], by_code[c2]["bed"]
        dx1, dy1 = by_code[c1]["meta"]["dims_mm"][:2]
        dx2, dy2 = by_code[c2]["meta"]["dims_mm"][:2]
        z_s = 1.5 if c1 == "K1" else 2.0
        gap = 55.0
        c1_xy = plot_2d_outline(ax, m1, z_s, (0.0, 0.0), col, 0.35)
        c2_xy = plot_2d_outline(ax, m2, z_s, (dx1 + gap - 15.0, 0.0), col, 0.35)
        draw_2d_arrow(ax, (dx1 + gap - 22.0, dy1 * 0.5), (dx1 + 4.0, dy1 * 0.5))
        draw_2d_badge(ax, (c1_xy[0] - 10, c1_xy[1]), c1)
        draw_2d_badge(ax, (c2_xy[0] + 10, c2_xy[1]), c2)
        tot_w = dx1 + gap + dx2
        span_x = tot_w * 0.56
        mid_x = tot_w * 0.48
        mid_y = max(dy1, dy2) * 0.5
        span_y = max(tot_w * 0.35, max(dy1, dy2) * 0.85)
        ax.set_xlim(mid_x - span_x, mid_x + span_x)
        ax.set_ylim(mid_y - span_y, mid_y + span_y)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(lbl, fontsize=10, fontweight="bold", color=INK)

    fig.savefig(IKEA_DIR / "step_02_flat_panels_2pc.png")
    plt.close(fig)


# =============================================================================
# STEP 03: ALL 4-PIECE 2x2 SUB-ASSEMBLIES (E, C, B)
# =============================================================================
def gen_step_03(by_code: dict[str, dict]) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15, 7.6), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    plt.subplots_adjust(left=0.03, right=0.97, top=0.83, bottom=0.04, wspace=0.10)
    draw_ikea_header(
        fig, "STEP 3",
        "Glue 4-Piece Panels (Join ① & ② First, Then ③)",
        ["E1–E4", "C1–C4", "B1–B4"],
        ["Glue", "Weights", "Keep B Separate"],
    )
    groups = [
        ("Floor Panel (E)", "E1", "E2", "E3", "E4", "#bc6c25"),
        ("Screen Panel (C)", "C1", "C2", "C3", "C4", "#457b9d"),
        ("Back Panel (B) — KEEP REMOVABLE!", "B1", "B2", "B3", "B4", HIGHLIGHT_TEAL),
    ]
    for ax, (title, bl, br, tl, tr, col) in zip(axes, groups):
        m_bl, m_br = by_code[bl]["bed"], by_code[br]["bed"]
        m_tl, m_tr = by_code[tl]["bed"], by_code[tr]["bed"]
        dx1, dy1 = by_code[bl]["meta"]["dims_mm"][:2]
        dy_top = by_code[tl]["meta"]["dims_mm"][1]
        gx, gy = 50.0, 58.0
        p_bl = plot_2d_outline(ax, m_bl, 2.0, (0.0, 0.0), col, 0.35)
        p_br = plot_2d_outline(ax, m_br, 2.0, (dx1 + gx, 0.0), col, 0.35)
        p_tl = plot_2d_outline(ax, m_tl, 2.0, (0.0, dy1 + gy), col, 0.35)
        p_tr = plot_2d_outline(ax, m_tr, 2.0, (dx1 + gx, dy1 + gy), col, 0.35)

        draw_2d_badge(ax, p_bl, bl)
        draw_2d_badge(ax, p_br, br)
        draw_2d_badge(ax, p_tl, tl)
        draw_2d_badge(ax, p_tr, tr)

        draw_2d_arrow(ax, (dx1 + gx - 6, dy1 * 0.5), (dx1 + 4, dy1 * 0.5))
        draw_2d_arrow(ax, (dx1 + gx - 6, dy1 + gy + dy_top * 0.5), (dx1 + 4, dy1 + gy + dy_top * 0.5))
        draw_2d_arrow(ax, (dx1 + 15, dy1 + gy - 8), (dx1 + 15, dy1 + 6))

        ax.text(dx1 + gx * 0.5, dy1 * 0.5 + 22, "1", fontsize=9, fontweight="bold", color="#fff",
                ha="center", va="center", bbox=dict(boxstyle="circle,pad=0.25", facecolor=INK))
        ax.text(dx1 + gx * 0.5, dy1 + gy + dy_top * 0.5 + 22, "2", fontsize=9, fontweight="bold", color="#fff",
                ha="center", va="center", bbox=dict(boxstyle="circle,pad=0.25", facecolor=INK))
        ax.text(dx1 + 42, dy1 + gy * 0.5, "3", fontsize=9, fontweight="bold", color="#fff",
                ha="center", va="center", bbox=dict(boxstyle="circle,pad=0.25", facecolor="#d62828"))

        ax.set_xlim(-35, dx1 * 2 + gx + 35)
        ax.set_ylim(-35, dy1 + gy + dy_top + 35)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(title, fontsize=10.5, fontweight="bold", color=INK)

    fig.savefig(IKEA_DIR / "step_03_flat_panels_4pc.png")
    plt.close(fig)


# =============================================================================
# STEP 04: CAPTIVE M4 HEX NUTS IN SL & SR LEDGES
# =============================================================================
def gen_step_04(by_code: dict[str, dict]) -> None:
    fig = plt.figure(figsize=(14, 8.6), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    draw_ikea_header(
        fig, "STEP 4",
        "Seat 10 × M4 Captive Hex Nuts in Ledges & Cleats",
        ["SL1–SL4", "SR1–SR4"],
        ["10 × M4 Nuts", "CA Glue Dot on Rim"],
    )
    ax1 = fig.add_axes([0.02, 0.04, 0.46, 0.80], projection="3d")
    ax2 = fig.add_axes([0.52, 0.04, 0.46, 0.80], projection="3d")

    sl_items = [(by_code[c]["world"], MUTED_GRAY, 0.98) for c in ["SL1", "SL2", "SL3", "SL4"]]
    render_3d_scene(ax1, sl_items, elev=22, azim=35, pad_frac=0.42)
    ax1.set_title("LEFT SIDE (SL) — 5 × M4 Nut Pockets", fontsize=11, fontweight="bold", color=INK)
    ov1 = make_overlay_axes(fig, ax1)
    for my in [272.0, 362.0]:
        draw_overlay_arrow_3d(fig, ax1, ov1, np.array([-140, my, 40]), np.array([-210, my, 96]))
    for mz in [110.0, 335.0, 515.0]:
        draw_overlay_arrow_3d(fig, ax1, ov1, np.array([-135, 95, mz]), np.array([-210, 30, mz]))
    draw_overlay_badge(fig, ax1, ov1, np.array([-212, 317, 99]), (0.76, 0.16), "2× M4 Underside Ledge (SL2)", "#fff3e6")
    draw_overlay_badge(fig, ax1, ov1, np.array([-212, 29, 335]), (0.76, 0.56), "3× M4 Rear Cleats (SL1/3/4)", "#fff3e6")

    sr_items = [(by_code[c]["world"], MUTED_GRAY, 0.98) for c in ["SR1", "SR2", "SR3", "SR4"]]
    render_3d_scene(ax2, sr_items, elev=22, azim=145, pad_frac=0.42)
    ax2.set_title("RIGHT SIDE (SR) — 5 × M4 Nut Pockets", fontsize=11, fontweight="bold", color=INK)
    ov2 = make_overlay_axes(fig, ax2)
    for my in [272.0, 362.0]:
        draw_overlay_arrow_3d(fig, ax2, ov2, np.array([140, my, 40]), np.array([210, my, 96]))
    for mz in [110.0, 335.0, 515.0]:
        draw_overlay_arrow_3d(fig, ax2, ov2, np.array([135, 95, mz]), np.array([210, 30, mz]))
    draw_overlay_badge(fig, ax2, ov2, np.array([212, 317, 99]), (0.24, 0.16), "2× M4 Underside Ledge (SR2)", "#fff3e6")
    draw_overlay_badge(fig, ax2, ov2, np.array([212, 29, 335]), (0.24, 0.56), "3× M4 Rear Cleats (SR1/3/4)", "#fff3e6")

    fig.savefig(IKEA_DIR / "step_04_captive_nuts.png")
    plt.close(fig)


# =============================================================================
# STEPS 05–08: LAYING LEFT SIDE FLAT & BUILDING SHELL UPWARD
# =============================================================================
def gen_shell_step(
    by_code: dict[str, dict],
    fname: str,
    step_num: str,
    title: str,
    parts_hdr: list[str],
    tools_hdr: list[str],
    base_codes: list[str],
    active_groups: list[tuple[list[str], str, float, str, tuple[float, float]]],
    include_right_side: bool = False,
    clamp_note: bool = False,
) -> None:
    fig = plt.figure(figsize=(13.5, 8.6), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    draw_ikea_header(fig, step_num, title, parts_hdr, tools_hdr)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.85], projection="3d")

    scene_items = [(lay_flat_left_down(by_code[c]["world"]), MUTED_GRAY, 0.98) for c in base_codes]

    active_info = []
    for codes, col, z_lift, badge_txt, ov_xy in active_groups:
        grp_pts = []
        z_tops = []
        for c in codes:
            mf = lay_flat_left_down(by_code[c]["world"])
            mf.apply_translation([0.0, 0.0, z_lift])
            scene_items.append((mf, col, 0.98))
            grp_pts.append(mf.centroid)
            z_tops.append(mf.bounds[1][2])
        cent = np.mean(grp_pts, axis=0)
        top_pt = np.array([cent[0], cent[1], max(z_tops)])
        active_info.append((cent, top_pt, z_lift, badge_txt, ov_xy))

    if include_right_side:
        for c in ["SR1", "SR2", "SR3", "SR4"]:
            mf = lay_flat_left_down(by_code[c]["world"])
            mf.apply_translation([0.0, 0.0, 145.0])
            scene_items.append((mf, HIGHLIGHT_ORANGE, 0.95))

    # Rear-top-left elevated view fans out every cross-panel cleanly!
    render_3d_scene(ax, scene_items, elev=28, azim=-122, pad_frac=0.40)
    ov = make_overlay_axes(fig, ax)

    for cent, top_pt, z_lift, badge_txt, ov_xy in active_info:
        if z_lift > 10.0:
            draw_overlay_arrow_3d(fig, ax, ov, top_pt + np.array([0, 0, 85]), top_pt + np.array([0, 0, 8]))
        draw_overlay_badge(fig, ax, ov, top_pt, ov_xy, badge_txt, "#fff8f2")

    if include_right_side:
        for px, py in [(620, 120), (540, 340), (260, 130), (120, 110)]:
            draw_overlay_arrow_3d(fig, ax, ov, np.array([px, py, 685]), np.array([px, py, 608]))
        draw_overlay_badge(fig, ax, ov, np.array([340, 180, 610]), (0.26, 0.86), "Right Side SR (SR1–SR4) Lower Down", "#fff3e6")
    if clamp_note:
        ov.text(
            0.03, 0.06,
            "1. Apply 4–6 Bar Clamps across Left-to-Right width until epoxy cures.\n"
            "2. Glue side trim stops JL & JR inside the marquee pocket behind Lexan/K.",
            fontsize=9.8, fontweight="bold", color=INK,
            bbox=dict(boxstyle="round,pad=0.45", facecolor="#fff8f2", edgecolor=HIGHLIGHT_ORANGE, lw=1.4),
            zorder=110,
        )

    fig.savefig(IKEA_DIR / fname)
    plt.close(fig)


# =============================================================================
# STEPS 09–11: UPRIGHT FINISHING (MARQUEE/SPEAKERS, CONTROL A, BACK B)
# =============================================================================
def gen_step_09(by_code: dict[str, dict]) -> None:
    fig = plt.figure(figsize=(13.5, 8.6), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    draw_ikea_header(
        fig, "STEP 9",
        "Install Speakers on H, LED Strip & Marquee Face",
        ["H1+H2", "JL", "JR", "K1+K2 (or Lexan)"],
        ["2 × 2\" Speakers", "8 × M3×16", "LED Strip"],
    )
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.85], projection="3d")
    shell_codes = [c for c in by_code if not c.startswith(("A", "B", "K"))]
    items = [(by_code[c]["world"], MUTED_GRAY, 0.98) for c in shell_codes]
    for c in ["H1", "H2"]:
        items.append((by_code[c]["world"], HIGHLIGHT_TEAL, 0.98))
    for c in ["JL", "JR"]:
        items.append((by_code[c]["world"], HIGHLIGHT_BLUE, 0.98))
    for c in ["K1", "K2"]:
        mk = by_code[c]["world"].copy()
        mk.apply_translation([0.0, 95.0, 0.0])
        items.append((mk, HIGHLIGHT_GOLD, 0.98))
    render_3d_scene(ax, items, elev=18, azim=132, pad_frac=0.40)
    ov = make_overlay_axes(fig, ax)

    draw_overlay_arrow_3d(fig, ax, ov, np.array([0, 265, 595]), np.array([0, 178, 595]))
    draw_overlay_arrow_3d(fig, ax, ov, np.array([-120, 135, 575]), np.array([-120, 135, 520]))
    draw_overlay_arrow_3d(fig, ax, ov, np.array([120, 135, 575]), np.array([120, 135, 520]))

    draw_overlay_badge(fig, ax, ov, np.array([0, 268, 595]), (0.20, 0.84), "K (K1+K2) or 1/8\" Lexan", "#fffbe6")
    draw_overlay_badge(fig, ax, ov, np.array([-120, 145, 515]), (0.83, 0.52), "Speaker L + 4× M3 (on H1)", "#e6f7f5")
    draw_overlay_badge(fig, ax, ov, np.array([120, 145, 515]), (0.18, 0.56), "Speaker R + 4× M3 (on H2)", "#e6f7f5")
    draw_overlay_badge(fig, ax, ov, np.array([-208, 160, 588]), (0.82, 0.85), "JL & JR Inside Pocket", "#ebf3fa")
    fig.savefig(IKEA_DIR / "step_09_marquee_and_speakers.png")
    plt.close(fig)


def gen_step_10(by_code: dict[str, dict]) -> None:
    fig = plt.figure(figsize=(13.5, 8.6), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    draw_ikea_header(
        fig, "STEP 10",
        "Wire Controls Outside, Bolt Control Panel A",
        ["A1+A2"],
        ["2 × Joysticks", "14 × Buttons", "4 × M4×20"],
    )
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.85], projection="3d")
    shell_codes = [c for c in by_code if not c.startswith(("A", "B"))]
    items = [(by_code[c]["world"], MUTED_GRAY, 0.98) for c in shell_codes]
    for c in ["A1", "A2"]:
        ma = by_code[c]["world"].copy()
        ma.apply_translation([0.0, 0.0, 95.0])
        items.append((ma, HIGHLIGHT_ORANGE, 0.98))
    render_3d_scene(ax, items, elev=22, azim=132, pad_frac=0.40)
    ov = make_overlay_axes(fig, ax)

    for mx in [-212.0, 212.0]:
        for my in [272.0, 362.0]:
            draw_overlay_arrow_3d(fig, ax, ov, np.array([mx, my, 290]), np.array([mx, my, 224]))
    draw_overlay_arrow_3d(fig, ax, ov, np.array([0, 315, 205]), np.array([0, 315, 130]))

    draw_overlay_badge(fig, ax, ov, np.array([0, 315, 224]), (0.22, 0.36), "A (A1+A2) Pre-Wired Controls", "#fff3e6")
    draw_overlay_badge(fig, ax, ov, np.array([212, 272, 255]), (0.20, 0.54), "2× M4×20 (Right Ledge)", "#ffffff")
    draw_overlay_badge(fig, ax, ov, np.array([-212, 362, 255]), (0.80, 0.45), "2× M4×20 (Left Ledge)", "#ffffff")
    fig.savefig(IKEA_DIR / "step_10_control_panel.png")
    plt.close(fig)


def gen_step_11(by_code: dict[str, dict]) -> None:
    fig = plt.figure(figsize=(13.5, 8.6), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    draw_ikea_header(
        fig, "STEP 11",
        "Install Electronics on E, Route Cord & Bolt Back B",
        ["B1–B4", "E1–E4"],
        ["Pi / PC", "Monitor", "Power Strip", "6 × M4×20"],
    )
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.85], projection="3d")
    shell_codes = [c for c in by_code if not c.startswith("B")]
    items = [(by_code[c]["world"], MUTED_GRAY, 0.98) for c in shell_codes]
    for c in ["B1", "B2", "B3", "B4"]:
        mb = by_code[c]["world"].copy()
        mb.apply_translation([0.0, -105.0, 0.0])
        items.append((mb, HIGHLIGHT_TEAL, 0.98))
    render_3d_scene(ax, items, elev=18, azim=-48, pad_frac=0.40)
    ov = make_overlay_axes(fig, ax)

    for mx in [-212.0, 212.0]:
        for mz in [110.0, 335.0, 515.0]:
            draw_overlay_arrow_3d(fig, ax, ov, np.array([mx, -170, mz]), np.array([mx, -110, mz]))
    draw_overlay_arrow_3d(fig, ax, ov, np.array([0, -105, 285]), np.array([0, -5, 285]))

    draw_overlay_badge(fig, ax, ov, np.array([-95, -105, 440]), (0.19, 0.72), "B (B1–B4) Cooling Vents UP", "#e6f7f5")
    draw_overlay_badge(fig, ax, ov, np.array([0, -105, 12]), (0.20, 0.14), "Power Cord Arch (26×24 mm)", "#fffbe6")
    draw_overlay_badge(fig, ax, ov, np.array([212, -135, 335]), (0.79, 0.56), "3× M4×20 Each Side (6 Total)", "#ffffff")
    fig.savefig(IKEA_DIR / "step_11_back_panel_final.png")
    plt.close(fig)


def main() -> None:
    IKEA_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    by_code = load_tile_meshes(manifest)

    gen_step_00(by_code)
    gen_step_01(by_code)
    gen_step_02(by_code)
    gen_step_03(by_code)
    gen_step_04(by_code)

    gen_shell_step(
        by_code, "step_05_lower_shell.png", "STEP 5",
        "Lay Left Side Flat & Press Floor (E) + Front (D)",
        ["SL1–SL4", "E1–E4", "D1–D2"],
        ["2-Part Epoxy / Glue", "Rubber Mallet"],
        ["SL1", "SL2", "SL3", "SL4"],
        [
            (["E1", "E2", "E3", "E4"], HIGHLIGHT_ORANGE, 85.0, "E (E1–E4) Floor", (0.83, 0.66)),
            (["D1", "D2"], HIGHLIGHT_TEAL, 110.0, "D (D1+D2) Front", (0.24, 0.78)),
        ],
    )

    gen_shell_step(
        by_code, "step_06_screen_and_marquee_lower.png", "STEP 6",
        "Press Screen (C) & Marquee Bottom (H) Into SL",
        ["C1–C4", "H1–H2"],
        ["2-Part Epoxy / Glue", "Rubber Mallet"],
        ["SL1", "SL2", "SL3", "SL4", "E1", "E2", "E3", "E4", "D1", "D2"],
        [
            (["C1", "C2", "C3", "C4"], HIGHLIGHT_BLUE, 95.0, "C (C1–C4) Screen", (0.20, 0.76)),
            (["H1", "H2"], HIGHLIGHT_TEAL, 110.0, "H (H1+H2) Speaker Grilles", (0.79, 0.75)),
        ],
    )

    gen_shell_step(
        by_code, "step_07_marquee_box.png", "STEP 7",
        "Install Trim (IB, IT), Top (F) & Back (G)",
        ["IB", "IT", "F1+F2", "G1+G2"],
        ["2-Part Epoxy / Glue", "Rubber Mallet"],
        ["SL1", "SL2", "SL3", "SL4", "E1", "E2", "E3", "E4", "D1", "D2", "C1", "C2", "C3", "C4", "H1", "H2"],
        [
            (["IB1", "IB2", "IT1", "IT2"], "#588157", 95.0, "IB & IT (Trim)", (0.80, 0.81)),
            (["F1", "F2"], HIGHLIGHT_GOLD, 115.0, "F (F1+F2) Top", (0.21, 0.84)),
            (["G1", "G2"], HIGHLIGHT_ORANGE, 95.0, "G (G1+G2) Back", (0.19, 0.65)),
        ],
    )

    gen_shell_step(
        by_code, "step_08_close_right_side.png", "STEP 8",
        "Glue Pockets, Lower Right Side (SR) & Clamp",
        ["SR1–SR4", "JL", "JR"],
        ["2-Part Epoxy", "Mallet", "4–6 Bar Clamps"],
        ["SL1", "SL2", "SL3", "SL4", "E1", "E2", "E3", "E4", "D1", "D2", "C1", "C2", "C3", "C4", "H1", "H2", "IB1", "IB2", "IT1", "IT2", "F1", "F2", "G1", "G2"],
        [],
        include_right_side=True,
        clamp_note=True,
    )

    gen_step_09(by_code)
    gen_step_10(by_code)
    gen_step_11(by_code)
    print(f"Generated 12 IKEA-style diagrams in {IKEA_DIR}/")


if __name__ == "__main__":
    main()
