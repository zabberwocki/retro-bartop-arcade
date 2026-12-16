# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "trimesh>=4.4.0",
#   "numpy>=1.26.0",
#   "scipy>=1.11.0",
#   "matplotlib>=3.8.0",
#   "shapely>=2.0.0",
#   "pymupdf>=1.24.0",
# ]
# ///
"""
Automated verification & visual rendering suite for all generated arcade STLs.
Asserts watertightness, single-component integrity, <= 325 mm build-plate limits,
Z=0 bed seating, tenon/mortise alignment, and exports 5 diagnostic PNG views.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import pymupdf
import trimesh

PREVIEW_DIR = Path("preview")
MANIFEST_PATH = PREVIEW_DIR / "manifest.json"


def check_all_stls(manifest: dict) -> list[dict]:
    """Run geometry, manifoldness, component, and dimension assertions on all STLs."""
    max_limit = manifest["params"]["MAX_TILE_MM"]
    all_entries = [manifest["coupon"]] + manifest["tiles"]
    failures = []
    results = []

    print(f"{'Code':<12} {'STL Name':<38} {'Dims (X x Y x Z mm)':<24} {'Vol(cm3)':>8} {'Watertight':>10} {'Parts':>6}")
    print("-" * 108)

    for entry in all_entries:
        path = Path(entry["stl_path"])
        if not path.exists():
            failures.append(f"Missing STL: {path}")
            continue
        mesh = trimesh.load_mesh(str(path))
        bmin, bmax = mesh.bounds
        dims = bmax - bmin
        comps = mesh.split(only_watertight=False)
        n_comps = len(comps)
        wt = bool(mesh.is_watertight and mesh.is_volume)
        vol_cm3 = float(mesh.volume / 1000.0) if wt else -1.0

        expected_comps = 4 if entry["name"] == "00_fit_test_coupon" else 1
        ok_dim = all(d <= max_limit for d in dims)
        ok_z0 = abs(bmin[2]) <= 0.02
        ok_comp = (n_comps == expected_comps)

        code = entry.get("code", "?")
        dim_str = f"{dims[0]:6.1f} x {dims[1]:6.1f} x {dims[2]:5.1f}"
        print(f"{code:<12} {entry['name']:<38} {dim_str:<24} {vol_cm3:8.1f} {str(wt):>10} {n_comps:>6}")

        if not wt:
            failures.append(f"{entry['name']}: not watertight/valid volume")
        if not ok_dim:
            failures.append(f"{entry['name']}: dims {dims.round(2)} exceed {max_limit} mm")
        if not ok_z0:
            failures.append(f"{entry['name']}: min_z={bmin[2]:.4f} != 0.0")
        if not ok_comp:
            failures.append(f"{entry['name']}: expected {expected_comps} component(s), got {n_comps}")

        results.append({
            "name": entry["name"],
            "panel": entry["panel"],
            "dims": dims,
            "bmin": bmin,
            "bmax": bmax,
            "vol_cm3": vol_cm3,
            "watertight": wt,
            "n_comps": n_comps,
            "mesh": mesh,
            "mat_l2w": np.array(entry["mat_l2w"]) if entry["mat_l2w"] else None,
        })

    # Verify assembled cabinet world bounds
    asm = trimesh.load_mesh(manifest["assembled_stl"])
    abmin, abmax = asm.bounds
    adims = abmax - abmin
    print("-" * 96)
    print(f"Assembled Cabinet World Bounds: X=[{abmin[0]:.2f}, {abmax[0]:.2f}], Y=[{abmin[1]:.2f}, {abmax[1]:.2f}], Z=[{abmin[2]:.2f}, {abmax[2]:.2f}]")
    print(f"Assembled Total Size (W x D x H): {adims[0]:.2f} x {adims[1]:.2f} x {adims[2]:.2f} mm")

    exp_w = manifest["params"]["W_INT"] + 2 * manifest["params"]["PANEL_T"]
    if abs(adims[0] - exp_w) > 0.2:
        failures.append(f"Assembled width {adims[0]:.2f} != expected {exp_w:.2f}")
    if abs(abmin[2]) > 0.05:
        failures.append(f"Assembled bottom min_z={abmin[2]:.3f} != 0")

    # Verify tenon clearance from side panel split seams (Z=210, Z=460, Y=215)
    for pname, mlist in manifest["tenons"].items():
        for m in mlist:
            zc, yc, half_l = m["z_center"], m["y_center"], m["len"] / 2.0
            if abs(zc - 210.0) < 15.0 or abs(zc - 460.0) < 15.0:
                failures.append(f"Tenon on {pname} too close to Z split: z={zc:.1f}")
            if pname == "E" and abs(yc - 215.0) < 15.0:
                failures.append(f"Floor E tenon too close to Y=215 split: y={yc:.1f}")

    # Verify Control Panel A holes clear center puzzle tabs & side ledges
    w_int = manifest["params"]["W_INT"]
    ledge_x = w_int / 2.0 - 16.0
    for h in manifest["control_holes_world"]:
        r = h["dia"] / 2.0
        if abs(h["x"]) + r > ledge_x - 2.0:
            failures.append(f"Control hole at x={h['x']:.1f} overlaps side ledge x={ledge_x:.1f}")
        # Check tabs at X=0, Y in [325, 365] (+/-18 mm around tabs)
        if 305.0 <= h["y"] <= 385.0 and abs(h["x"]) - r < 22.0:
            failures.append(f"Control hole ({h['x']:.1f}, {h['y']:.1f}) too close to center puzzle tab")

    if failures:
        print("\nVERIFICATION FAILURES:")
        for f in failures:
            print("  ERROR:", f)
        raise SystemExit(1)
    print("\nALL GEOMETRIC & MANIFOLD ASSERTIONS PASSED!")
    return results


def render_3d_subplot(ax, meshes_with_colors: list[tuple[trimesh.Trimesh, str]], elev: float, azim: float, title: str) -> None:
    """Fast decimated 3D triangle plotter in matplotlib (renders clean shaded surfaces)."""
    all_pts = []
    for mesh, color in meshes_with_colors:
        verts = mesh.vertices
        faces = mesh.faces
        # Subsample only if giant mesh for crisp fast plot
        if len(faces) > 6000:
            step = max(1, len(faces) // 5000)
            faces = faces[::step]
        tris = verts[faces]
        # Compute simple directional shading
        v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
        normals = np.cross(v1 - v0, v2 - v0)
        norms = np.linalg.norm(normals, axis=1, keepdims=True) + 1e-12
        normals = normals / norms
        light = np.array([0.4, 0.5, 0.77])
        light /= np.linalg.norm(light)
        intensity = 0.45 + 0.55 * np.clip(np.abs(normals @ light), 0, 1)

        import matplotlib.colors as mcolors
        base_rgb = np.array(mcolors.to_rgb(color))
        face_colors = np.clip(base_rgb[None, :] * intensity[:, None], 0, 1)

        poly = Poly3DCollection(tris, facecolors=face_colors, edgecolors="none", alpha=0.98)
        ax.add_collection3d(poly)
        all_pts.append(mesh.bounds)

    bounds = np.vstack(all_pts)
    bmin = bounds.min(axis=0)
    bmax = bounds.max(axis=0)
    center = 0.5 * (bmin + bmax)
    span = max(bmax - bmin) * 0.55
    ax.set_xlim(center[0] - span, center[0] + span)
    ax.set_ylim(center[1] - span, center[1] + span)
    ax.set_zlim(center[2] - span, center[2] + span)
    ax.view_init(elev=elev, azim=azim)
    ax.set_box_aspect([1, 1, 1])
    ax.set_xlabel("X (mm)", fontsize=8)
    ax.set_ylabel("Y (mm)", fontsize=8)
    ax.set_zlabel("Z (mm)", fontsize=8)
    ax.set_title(title, fontsize=10, fontweight="bold")


def generate_previews(manifest: dict, results: list[dict]) -> None:
    """Render 5 high-res verification PNGs into preview/."""
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    panel_colors = {
        "Side_L": "#c7a377",
        "Side_R": "#b89367",
        "A": "#e07a5f",
        "B": "#81b29a",
        "C": "#3d405b",
        "D": "#d4a373",
        "E": "#bc6c25",
        "F": "#dda15e",
        "G": "#9c6644",
        "H": "#606c38",
        "I_bot": "#588157",
        "I_top": "#588157",
        "J_left": "#457b9d",
        "J_right": "#457b9d",
        "K": "#a8dadc",
    }

    # Gather world-space meshes
    world_meshes = []
    for r in results:
        if r["mat_l2w"] is None:
            continue
        mw = r["mesh"].copy()
        mw.apply_transform(r["mat_l2w"])
        world_meshes.append((r, mw))

    # -------------------------------------------------------------------------
    # PNG 1: 2D Side Section & Cross-Panel Fit (Y-Z slice at X=0 + Side Profile)
    # -------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(9, 11), dpi=160)
    # Plot Left Side Panel outline via mesh cross-section at X = -227 (center of side wall)
    side_l_meshes = [mw for r, mw in world_meshes if r["panel"] == "Side_L"]
    for sm in side_l_meshes:
        sec = sm.section(plane_origin=[-227.0, 0, 0], plane_normal=[1, 0, 0])
        if sec is not None:
            for ent in sec.entities:
                pts = sec.vertices[ent.points]
                ax.plot(pts[:, 1], pts[:, 2], color="#5c4033", lw=1.6, label="Side Panel Tile")
    # Plot cross-sections of all cross-panels at X = 0 (and J_left at X = -210)
    for r, mw in world_meshes:
        if r["panel"] in ("Side_L", "Side_R"):
            continue
        px = -210.0 if r["panel"] in ("J_left",) else (210.0 if r["panel"] == "J_right" else 0.0)
        sec = mw.section(plane_origin=[px, 0, 0], plane_normal=[1, 0, 0])
        if sec is not None:
            col = panel_colors.get(r["panel"], "#333333")
            for ent in sec.entities:
                pts = sec.vertices[ent.points]
                ax.fill(pts[:, 1], pts[:, 2], color=col, alpha=0.65, edgecolor="black", lw=1.0)
    # Highlight side panel split lines
    ax.axhline(210.0, color="red", ls="--", lw=1.0, alpha=0.7, label="Side Z=210 split")
    ax.axhline(460.0, color="red", ls="--", lw=1.0, alpha=0.7, label="Side Z=460 split")
    ax.plot([215.0, 215.0], [0, 210.0], color="blue", ls="--", lw=1.0, alpha=0.7, label="Side Y=215 split")
    # Annotate tenons
    for pname, mlist in manifest["tenons"].items():
        for m in mlist:
            if m["x_side"] < 0:
                ax.plot(m["y_center"], m["z_center"], "o", color="gold", mec="black", ms=6)
    ax.set_aspect("equal")
    ax.set_xlim(-20, 460)
    ax.set_ylim(-20, 740)
    ax.grid(True, ls=":", alpha=0.5)
    ax.set_xlabel("Y Depth (mm, 0=Back, 432=Front)")
    ax.set_ylabel("Z Height (mm, 0=Tabletop)")
    ax.set_title("2D Cross-Section (X=0 Panels A-K + Side Profile, Splits & Tenons)")
    # Deduplicated legend
    handles, labels = ax.get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    ax.legend(by_label.values(), by_label.keys(), loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(PREVIEW_DIR / "01_side_section_2d.png")
    plt.close(fig)

    # -------------------------------------------------------------------------
    # PNG 2: Control Panel A Top-Down Verification (Page 19 Holes + Center Seam)
    # -------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(10, 5), dpi=160)
    for r, mw in world_meshes:
        if r["panel"] == "A":
            sec = mw.section(plane_origin=[0, 0, 127.0], plane_normal=[0, 0, 1])
            if sec is not None:
                col = "#e07a5f" if "left" in r["name"] else "#f2cc8f"
                for ent in sec.entities:
                    pts = sec.vertices[ent.points]
                    ax.plot(pts[:, 0], pts[:, 1], color="black", lw=1.4)
                    ax.fill(pts[:, 0], pts[:, 1], color=col, alpha=0.35)
    # Mark side support ledges (16 mm inward)
    w_half = manifest["params"]["W_INT"] / 2.0
    ax.axvspan(-w_half, -w_half + 16.0, color="gray", alpha=0.25, label="Side Support Ledge (16 mm)")
    ax.axvspan(w_half - 16.0, w_half, color="gray", alpha=0.25)
    # Annotate holes & M4 mounts
    for h in manifest["control_holes_world"]:
        c = patches.Circle((h["x"], h["y"]), h["dia"] / 2.0, fill=False, ec="navy", lw=1.5)
        ax.add_patch(c)
        ax.text(h["x"], h["y"], f"{h['dia']:.1f}", ha="center", va="center", fontsize=6.5, color="navy")
    for mx, my in manifest["a_m4_world"]:
        c = patches.Circle((mx, my), 2.2, color="crimson")
        ax.add_patch(c)
    ax.set_aspect("equal")
    ax.set_xlim(-240, 240)
    ax.set_ylim(215, 420)
    ax.grid(True, ls=":", alpha=0.5)
    ax.set_xlabel("X Width (mm)")
    ax.set_ylabel("Y Depth (mm, 230=Screen, 407=Front)")
    ax.set_title("Control Panel (A) Top Slice: Page 19 Holes, Center Puzzle Tabs & M4 Mounts")
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(PREVIEW_DIR / "02_control_panel_2d.png")
    plt.close(fig)

    # -------------------------------------------------------------------------
    # PNG 3: Assembled & Exploded 3D Cabinet Views
    # -------------------------------------------------------------------------
    fig = plt.figure(figsize=(16, 6), dpi=150)
    ax1 = fig.add_subplot(131, projection="3d")
    ax2 = fig.add_subplot(132, projection="3d")
    ax3 = fig.add_subplot(133, projection="3d")

    asm_list = [(mw, panel_colors.get(r["panel"], "#999999")) for r, mw in world_meshes]
    render_3d_subplot(ax1, asm_list, elev=22, azim=-48, title="Assembled Rear-Right Isometric (Vents & B)")
    render_3d_subplot(ax2, asm_list, elev=22, azim=135, title="Assembled Front-Left Isometric")

    # Exploded view: push Side_L left -80, Side_R right +80, A up +70, B back -80, C forward +40, D forward +70, K forward +70
    exp_list = []
    offsets = {
        "Side_L": np.array([-85, 0, 0]),
        "Side_R": np.array([85, 0, 0]),
        "A": np.array([0, 35, 70]),
        "B": np.array([0, -90, 0]),
        "C": np.array([0, 35, 0]),
        "D": np.array([0, 75, -15]),
        "E": np.array([0, 0, -55]),
        "F": np.array([0, 0, 65]),
        "G": np.array([0, -50, 45]),
        "H": np.array([0, 20, -25]),
        "I_bot": np.array([0, 45, 0]),
        "I_top": np.array([0, 45, 0]),
        "J_left": np.array([0, 45, 0]),
        "J_right": np.array([0, 45, 0]),
        "K": np.array([0, 95, 0]),
    }
    for r, mw in world_meshes:
        m_exp = mw.copy()
        off = offsets.get(r["panel"], np.zeros(3))
        m_exp.apply_translation(off)
        exp_list.append((m_exp, panel_colors.get(r["panel"], "#999999")))
    render_3d_subplot(ax3, exp_list, elev=22, azim=-48, title="Exploded 3D Cabinet View")

    fig.tight_layout()
    fig.savefig(PREVIEW_DIR / "03_assembled_3d_views.png")
    plt.close(fig)

    # -------------------------------------------------------------------------
    # PNG 4: All 39 STL Footprints Verified Inside 340 x 340 mm Build Plate
    # -------------------------------------------------------------------------
    n_tot = len(results)
    cols = 8
    rows = math.ceil(n_tot / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(20, rows * 2.7), dpi=130)
    axes = np.array(axes).ravel()
    bed = manifest["params"]["BED_LIMIT_MM"]
    safe = manifest["params"]["MAX_TILE_MM"]

    for i, r in enumerate(results):
        ax = axes[i]
        # Draw 340 x 340 bed and 325 x 325 safe cap
        ax.add_patch(patches.Rectangle((0, 0), bed, bed, fill=False, ec="red", lw=1.2, ls="-"))
        ax.add_patch(patches.Rectangle((0, 0), safe, safe, fill=False, ec="green", lw=0.8, ls="--"))
        # Draw top-down footprint (hull/vertices projected to XY) centered in 340x340 bed
        dx, dy, dz = r["dims"]
        ox = (bed - dx) / 2.0
        oy = (bed - dy) / 2.0
        # Draw top-down footprint by slicing at z=2.0 mm (and z=0.5 mm for thin K)
        z_slice = min(1.5, dz * 0.4)
        sec = r["mesh"].section(plane_origin=[0, 0, z_slice], plane_normal=[0, 0, 1])
        if sec is not None:
            for ent in sec.entities:
                pts = sec.vertices[ent.points] - r["bmin"][:3] + np.array([ox, oy, 0])
                ax.plot(pts[:, 0], pts[:, 1], color="#264653", lw=1.1)
        ax.add_patch(patches.Rectangle((ox, oy), dx, dy, fill=False, ec="#e76f51", lw=0.7, ls=":"))
        ax.set_xlim(-10, bed + 10)
        ax.set_ylim(-10, bed + 10)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        short_name = r["name"][:22]
        ax.set_title(f"{short_name}\n{dx:.0f}x{dy:.0f}x{dz:.1f} mm", fontsize=7.5)

    for j in range(n_tot, len(axes)):
        axes[j].axis("off")

    fig.suptitle("All 39 Exported STL Tiles Inside 340 x 340 mm Build Plate (Red=340 mm, Green=325 mm cap)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(PREVIEW_DIR / "04_build_plates_340mm.png")
    plt.close(fig)

    # -------------------------------------------------------------------------
    # PNG 5: Joint Detail Close-Up (Fit-Test Coupon 3D & Dual-Zone Cross-Section)
    # -------------------------------------------------------------------------
    coupon_mesh = results[0]["mesh"]
    fig = plt.figure(figsize=(13, 5.5), dpi=150)
    ax_3d = fig.add_subplot(121, projection="3d")
    render_3d_subplot(ax_3d, [(coupon_mesh, "#e09f3e")], elev=32, azim=-55, title="00_fit_test_coupon.stl (Puzzle Tabs + Mortise/Tenon)")

    # Cross-section across puzzle tab AND across 45-deg self-supporting tenon!
    ax_cs = fig.add_subplot(122)
    sec_male = coupon_mesh.section(plane_origin=[0, 25.0, 0], plane_normal=[0, 1, 0])
    if sec_male is not None:
        for ent in sec_male.entities:
            pts = sec_male.vertices[ent.points]
            ax_cs.plot(pts[:, 0], pts[:, 2], color="#1d3557", lw=1.8, label="Puzzle Tab (Y=25)")
    # Also slice tenon_block along X=90 (center of 45-deg tenon!) to show self-supporting ramp
    sec_ten = coupon_mesh.section(plane_origin=[90.0, 0, 0], plane_normal=[1, 0, 0])
    if sec_ten is not None:
        for ent in sec_ten.entities:
            pts = sec_ten.vertices[ent.points]
            # Shift Y by -25 so both cross-sections sit neatly in plot
            ax_cs.plot(pts[:, 1] - 25.0, pts[:, 2], color="#b5179e", lw=1.8, ls="--", label="45-deg Tenon (X=90)")
    ax_cs.set_xlim(35, 95)
    ax_cs.set_ylim(-1, 14.5)
    ax_cs.set_aspect("equal")
    ax_cs.grid(True, ls=":", alpha=0.6)
    ax_cs.set_xlabel("Coord (mm)")
    ax_cs.set_ylabel("Z Print Height (mm, 0..12.7)")
    ax_cs.set_title("Cross-Section: 0.50 mm Glue Channel & 45-deg Tenon", fontsize=10)
    handles, labels = ax_cs.get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    ax_cs.legend(by_label.values(), by_label.keys(), loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(PREVIEW_DIR / "05_joint_detail_closeup.png")
    plt.close(fig)

    print("Saved 5 verification PNGs to preview/")


if __name__ == "__main__":
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    results = check_all_stls(manifest)
    generate_previews(manifest, results)
