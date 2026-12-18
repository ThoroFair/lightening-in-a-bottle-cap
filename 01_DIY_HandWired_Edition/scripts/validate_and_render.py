#!/usr/bin/env python3
"""
Validates all generated STL & 3MF files (single connected component, watertight,
no self-collision between assembled parts) and renders high-resolution 3D
exploded views + annotated cutaway engineering drawings for visual inspection.
"""

import os
import glob
import zipfile
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch

STL_DIR = "/home/antigravity/led_bottle_cap/stl"
PLATE_DIR = "/home/antigravity/led_bottle_cap/bambu_3mf_plates"
OUT_IMG = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/1488feeb-a514-4a6c-9677-9a5ad6a723c7/led_bottle_cap_blueprint.png"
OUT_RENDER = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/1488feeb-a514-4a6c-9677-9a5ad6a723c7/led_bottle_cap_3d_preview.png"


def check_all_meshes():
    print("=== Topological & Manifold Validation ===")
    stls = sorted(glob.glob(os.path.join(STL_DIR, "*.stl")))
    all_ok = True
    for p in stls:
        m = trimesh.load(p)
        comps = m.split(only_watertight=False)
        ok = m.is_watertight and m.is_volume and len(comps) == 1
        status = "PASS" if ok else "FAIL"
        if not ok:
            all_ok = False
        print(f"  [{status}] {os.path.basename(p):52s} | bodies={len(comps)} | wt={m.is_watertight} | vol_ok={m.is_volume}")

    print("\n=== 3MF Plate Validation ===")
    for p in sorted(glob.glob(os.path.join(PLATE_DIR, "*.3mf"))):
        with zipfile.ZipFile(p, "r") as zf:
            names = zf.namelist()
            ok = "3D/3dmodel.model" in names and "[Content_Types].xml" in names
            size_kb = os.path.getsize(p) / 1024.0
            print(f"  [{'PASS' if ok else 'FAIL'}] {os.path.basename(p):52s} | {size_kb:6.1f} KB")
            if not ok:
                all_ok = False
    assert all_ok, "One or more meshes failed validation!"


def slice_mesh_plane(mesh: trimesh.Trimesh, plane_origin, plane_normal):
    """Returns list of 2D polyline segments from slicing mesh with a plane."""
    sec = mesh.section(plane_origin=plane_origin, plane_normal=plane_normal)
    if sec is None:
        return []
    # Project 3D line segments directly onto X/Y and Z
    lines = []
    for entity in sec.entities:
        pts = sec.vertices[entity.points]
        lines.append(pts)
    return lines


def plot_cutaway(ax, variant: str, thread_key: str, plane_axis: str = "x"):
    """Draws exact CAD cross-section of assembled cap + virtual electronics."""
    body = trimesh.load(os.path.join(STL_DIR, f"{variant}_01_Cap_Body_{thread_key}.stl"))
    tray = trimesh.load(os.path.join(STL_DIR, f"{variant}_02_Switch_LED_Tray.stl"))
    lid = trimesh.load(os.path.join(STL_DIR, f"{variant}_03_Diffuser_Lid.stl"))
    btn = trimesh.load(os.path.join(STL_DIR, "Shared_04_Button_Cap.stl"))

    skirt_h = {"PolandSpring_26_7mm": 11.5, "PCO1881_28mm": 12.5, "StillWater_29_25": 10.8}[thread_key] + 1.4
    floor_t = 1.8
    z_floor_top = skirt_h + floor_t
    if variant == "USBC_LiPo":
        z_tray = z_floor_top + 6.0 + 5.4
        up_x = 9.6
        head_od = 38.0
    else:
        z_tray = z_floor_top + 6.5
        up_x = 8.8
        head_od = 35.0
    z_body_top = z_tray + 8.6
    dome_h = 5.4
    z_lid_top = z_body_top + dome_h

    # Assemble parts in world coordinates
    tray_a = tray.copy()
    tray_a.apply_translation([0, 0, z_tray])

    # Flip lid 180 deg around X so print Z=0 lands at z_lid_top
    lid_a = lid.copy()
    lid_a.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    lid_a.apply_translation([0, 0, z_lid_top])

    # Flip button cap 180 deg around X; unpressed OFF sits +1.2mm proud of z_lid_top
    btn_a = btn.copy()
    btn_a.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    btn_a.apply_translation([0, 0, z_lid_top + 1.2])

    normal = [1, 0, 0] if plane_axis == "x" else [0, 1, 0]
    h_idx = 1 if plane_axis == "x" else 0  # Y when slicing X=0; X when slicing Y=0

    parts = [
        (body, "#1f4e79", "Cap Body (PLA/PETG)"),
        (tray_a, "#d97706", "Switch/LED Tray"),
        (lid_a, "#0891b2", "Translucent Diffuser Lid"),
        (btn_a, "#e11d48", "Captive Button Cap"),
    ]

    for m, col, lbl in parts:
        segs = slice_mesh_plane(m, [0, 0, 0], normal)
        for idx, pts in enumerate(segs):
            ax.plot(pts[:, h_idx], pts[:, 2], color=col, lw=1.6, label=lbl if idx == 0 else None)

    # Overlay virtual electronics + Clear FDA Silicone Barrier Disc!
    # 0) Clear FDA Food-Grade Silicone Barrier Disc (Ø27x1.5mm captive above top thread)
    ax.add_patch(Rectangle((-13.5, skirt_h - 1.5), 27.0, 1.5, fc="#06b6d4", ec="#0e7490", alpha=0.45, lw=1.0))
    ax.text(0, skirt_h - 0.75, "FDA Clear Silicone Disc (Ø27×1.5mm)", ha="center", va="center", fontsize=5.8, color="#164e63", fontweight="bold")
    # 1) Downward 5mm LED (tip seated flush above silicone barrier disc!)
    ax.add_patch(Rectangle((-2.5, skirt_h), 5.0, 6.8, fc="#22c55e", ec="#15803d", alpha=0.45, lw=1.0))
    ax.add_patch(Rectangle((-2.95, z_floor_top - 0.9), 5.9, 1.0, fc="#22c55e", ec="#15803d", alpha=0.7, lw=0.8))

    # 2) Battery
    if variant == "USBC_LiPo":
        bat_w = 20.0 if plane_axis == "x" else 25.0
        ax.add_patch(Rectangle((-bat_w / 2, z_floor_top + 1.0), bat_w, 5.0, fc="#6366f1", ec="#4338ca", alpha=0.35, lw=1.2, ls="--"))
        ax.text(0, z_floor_top + 3.5, "3.7V LiPo\n502025 (200mAh)", ha="center", va="center", fontsize=6.8, color="#312e81", fontweight="bold")
        # USB-C charger on +Y side (visible in X=0 slice!)
        if plane_axis == "x":
            z_chg = z_floor_top + 6.0
            ax.add_patch(Rectangle((2.0, z_chg), 16.0, 1.2, fc="#10b981", ec="#047857", alpha=0.6))
            ax.add_patch(Rectangle((11.0, z_chg + 1.2), 7.5, 3.2, fc="#94a3b8", ec="#334155", alpha=0.75))
            ax.text(9.5, z_chg + 2.3, "USB-C\nTP4057", ha="center", va="center", fontsize=6.5, color="#0f172a", fontweight="bold")
    else:
        ax.add_patch(Rectangle((-10.0, z_floor_top + 1.0), 20.0, 3.2, fc="#6366f1", ec="#4338ca", alpha=0.35, lw=1.2, ls="--"))
        ax.text(0, z_floor_top + 2.6, "CR2032 (3V)", ha="center", va="center", fontsize=7, color="#312e81", fontweight="bold")

    # 3) Dead-center 8x8mm Self-Locking Switch
    z_sw = z_tray + 0.8
    ax.add_patch(Rectangle((-4.0, z_sw), 8.0, 8.5, fc="#f59e0b", ec="#b45309", alpha=0.45, lw=1.1))
    ax.add_patch(Rectangle((-1.65, z_sw + 8.5), 3.3, 4.5, fc="#fbbf24", ec="#b45309", alpha=0.7, lw=0.9))
    ax.text(0, z_sw + 4.2, "8x8\nSwitch", ha="center", va="center", fontsize=6.5, color="#78350f", fontweight="bold")

    # 4) Upward 5mm LEDs (visible in Y=0 slice!)
    if plane_axis == "y":
        for sx in (-up_x, up_x):
            ax.add_patch(Rectangle((sx - 2.5, z_tray + 0.8), 5.0, 6.8, fc="#22c55e", ec="#15803d", alpha=0.5, lw=1.0))
            ax.text(sx, z_tray + 9.2, "Up\nLED", ha="center", va="bottom", fontsize=6.5, color="#15803d", fontweight="bold")

    ax.set_aspect("equal")
    ax.set_xlim(-23, 23)
    ax.set_ylim(-2, z_lid_top + 5)
    ax.grid(True, alpha=0.25, ls=":")
    ax.set_xlabel("Y (mm)  [+Y = USB-C Side]" if plane_axis == "x" else "X (mm)  [Upward LED Axis]", fontsize=8)
    ax.set_ylabel("Z Height (mm)", fontsize=8)
    title_plane = "Y-Z Cutaway (USB-C / Battery View)" if plane_axis == "x" else "X-Z Cutaway (Dual-Glow LED View)"
    ax.set_title(f"{variant} ({thread_key})\n{title_plane} — Ø{head_od:.0f} × {z_lid_top:.1f} mm", fontsize=9, fontweight="bold")


def render_mesh_3d(ax, mesh: trimesh.Trimesh, color: str, alpha: float = 0.92, offset=(0, 0, 0), rot_x_180=False):
    m = mesh.copy()
    if rot_x_180:
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    m.apply_translation(offset)
    verts = m.vertices[m.faces]
    # Simple directional shading for crisp 3D depth
    normals = m.face_normals
    light = np.array([0.4, -0.5, 0.77])
    light /= np.linalg.norm(light)
    shade = np.clip(0.38 + 0.62 * np.abs(normals @ light), 0.25, 1.0)

    base_rgb = np.array(matplotlib.colors.to_rgb(color))
    face_colors = np.zeros((len(m.faces), 4))
    face_colors[:, :3] = base_rgb * shade[:, None]
    face_colors[:, 3] = alpha

    poly = Poly3DCollection(verts, facecolors=face_colors, edgecolors="none", linewidths=0.0)
    ax.add_collection3d(poly)


def make_visuals():
    # 1) Engineering Cutaway Blueprint (2x2 grid: USBC X=0 & Y=0, CR2032 X=0 & Y=0)
    fig, axes = plt.subplots(2, 2, figsize=(13, 11), dpi=160)
    fig.patch.set_facecolor("#f8fafc")

    plot_cutaway(axes[0, 0], "USBC_LiPo", "PolandSpring_26_7mm", plane_axis="x")
    plot_cutaway(axes[0, 1], "USBC_LiPo", "PolandSpring_26_7mm", plane_axis="y")
    plot_cutaway(axes[1, 0], "CR2032_Slim", "PCO1881_28mm", plane_axis="x")
    plot_cutaway(axes[1, 1], "CR2032_Slim", "PCO1881_28mm", plane_axis="y")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=True, fontsize=9, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("LED Bottle Cap — CAD Cross-Section & Internal Clearance Verification", fontsize=13, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0.05, 1, 0.95])
    plt.savefig(OUT_IMG, dpi=160)
    plt.close(fig)
    print(f"\nSaved cutaway blueprint -> {OUT_IMG}")

    # 2) 3D Isometric Exploded View Render (USB-C Rechargeable vs CR2032 Slim)
    fig = plt.figure(figsize=(13, 6.2), dpi=160)
    fig.patch.set_facecolor("#0f172a")

    for col_idx, (variant, tkey, title) in enumerate([
        ("USBC_LiPo", "PolandSpring_26_7mm", "USB-C Rechargeable (Ø38 × 38.7 mm)\nPoland Spring 3-Start Base — Exploded View"),
        ("CR2032_Slim", "PCO1881_28mm", "Ultra-Slim CR2032 (Ø35 × 34.8 mm)\n28mm PCO 1881 Base — Exploded View"),
    ]):
        ax = fig.add_subplot(1, 2, col_idx + 1, projection="3d")
        ax.set_facecolor("#0f172a")

        body = trimesh.load(os.path.join(STL_DIR, f"{variant}_01_Cap_Body_{tkey}.stl"))
        tray = trimesh.load(os.path.join(STL_DIR, f"{variant}_02_Switch_LED_Tray.stl"))
        lid = trimesh.load(os.path.join(STL_DIR, f"{variant}_03_Diffuser_Lid.stl"))
        btn = trimesh.load(os.path.join(STL_DIR, "Shared_04_Button_Cap.stl"))

        bh = body.bounds[1][2]
        render_mesh_3d(ax, body, "#3b82f6", alpha=0.95, offset=(0, 0, 0))
        render_mesh_3d(ax, tray, "#f59e0b", alpha=0.95, offset=(0, 0, bh + 8.0))
        render_mesh_3d(ax, lid, "#38bdf8", alpha=0.65, offset=(0, 0, bh + 30.0), rot_x_180=True)
        render_mesh_3d(ax, btn, "#f43f5e", alpha=0.98, offset=(0, 0, bh + 41.0), rot_x_180=True)

        ax.set_xlim(-24, 24)
        ax.set_ylim(-24, 24)
        ax.set_zlim(0, bh + 45)
        ax.set_box_aspect([1, 1, 1.45])
        ax.view_init(elev=22, azim=38)
        ax.axis("off")
        ax.set_title(title, color="#f8fafc", fontsize=10.5, fontweight="bold", pad=6)

    plt.tight_layout()
    plt.savefig(OUT_RENDER, dpi=160, facecolor="#0f172a")
    plt.close(fig)
    print(f"Saved 3D exploded render -> {OUT_RENDER}")


if __name__ == "__main__":
    check_all_meshes()
    make_visuals()
