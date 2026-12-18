#!/usr/bin/env python3
"""
Topological validation + cross-section cutaway blueprint + 3D exploded view +
annotated KiCad PCB layout preview for the Commercial PCB Edition.
"""

import os
import math
import zipfile
import subprocess
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle, FancyBboxPatch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PIL import Image

COMM_DIR = "/home/antigravity/led_bottle_cap/commercial_pcb_edition"
STL_DIR = os.path.join(COMM_DIR, "cad", "stl")
PLATE_DIR = os.path.join(COMM_DIR, "cad", "bambu_3mf_plates")
PCB_DIR = os.path.join(COMM_DIR, "pcb")
ARTIFACT_DIR = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/1488feeb-a514-4a6c-9677-9a5ad6a723c7"


def validate_meshes():
    print("=== 1. Commercial STL Topological & Manifold Check ===")
    all_ok = True
    for fn in sorted(os.listdir(STL_DIR)):
        if not fn.endswith(".stl"):
            continue
        m = trimesh.load(os.path.join(STL_DIR, fn))
        bodies = len(m.split(only_watertight=False))
        wt = m.is_watertight
        vol = m.volume
        ext = m.extents
        ok = wt and (bodies == 1) and (vol > 100.0)
        if not ok:
            all_ok = False
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {fn:48s} | bodies={bodies} | wt={wt} | vol={vol/1000:5.2f} cm3 | {ext[0]:.1f}x{ext[1]:.1f}x{ext[2]:.1f} mm")

    print("\n=== 2. Commercial Bambu Studio 3MF Archive Check ===")
    for fn in sorted(os.listdir(PLATE_DIR)):
        if not fn.endswith(".3mf"):
            continue
        p = os.path.join(PLATE_DIR, fn)
        with zipfile.ZipFile(p, "r") as zf:
            names = zf.namelist()
            has_model = "3D/3dmodel.model" in names
            has_ct = "[Content_Types].xml" in names
            ok = has_model and has_ct
            if not ok:
                all_ok = False
            print(f"  [{'PASS' if ok else 'FAIL'}] {fn:46s} | size={os.path.getsize(p)/1024:6.1f} KB")

    if not all_ok:
        raise RuntimeError("Commercial CAD validation failed!")
    print("\nALL COMMERCIAL STLs AND 3MF PLATES PASSED 100%!")


def plot_slice_yz(ax, mesh: trimesh.Trimesh, color: str, z_shift: float = 0.0, flip_z: bool = False, flip_z_max: float = 0.0, lw: float = 1.4, plane_normal=None):
    m = mesh.copy()
    if flip_z:
        m.apply_scale([1.0, 1.0, -1.0])
        m.apply_translation([0.0, 0.0, flip_z_max])
    if z_shift != 0.0:
        m.apply_translation([0.0, 0.0, z_shift])

    if plane_normal is None:
        plane_normal = [1.0, 0.0, 0.0]
    sec = m.section(plane_origin=[0.0, 0.0, 0.0], plane_normal=plane_normal)
    if sec is None:
        return
    # Project onto (u, z) plane orthogonal to plane_normal
    n = np.array(plane_normal, dtype=float)
    n /= np.linalg.norm(n)
    z_axis = np.array([0.0, 0.0, 1.0])
    u_axis = np.cross(z_axis, n)
    u_axis /= np.linalg.norm(u_axis)

    for ent in sec.entities:
        pts3 = sec.vertices[ent.points]
        us = pts3 @ u_axis
        zs = pts3[:, 2]
        ax.plot(us, zs, color=color, linewidth=lw)


def render_commercial_blueprint():
    body = trimesh.load(os.path.join(STL_DIR, "Commercial_01_Cap_Body_PolandSpring_26_7mm.stl"))
    lid = trimesh.load(os.path.join(STL_DIR, "Commercial_02_ScrewLock_Diffuser_Lid.stl"))
    btn = trimesh.load(os.path.join(STL_DIR, "Commercial_03_Button_Cap.stl"))

    # Assembled Z references (Poland Spring skirt_h = 11.5 + 1.4 silicone seat = 12.9, floor = 1.8, batt_bay = 6.2, pcb = 1.6, rim = +8.6)
    z_floor_bot = 11.5 + 1.4       # 12.9
    z_floor_top = z_floor_bot + 1.8  # 14.7
    z_pcb_bot = z_floor_top + 6.2  # 20.9
    z_pcb_top = z_pcb_bot + 1.6    # 22.5
    z_body_top = z_pcb_top + 8.6   # 31.1
    dome_h = 5.4
    z_cap_top = z_body_top + dome_h  # 36.5

    fig, axes = plt.subplots(1, 2, figsize=(16, 7.6), facecolor="#0d1117")
    fig.suptitle(
        "Commercial PCB Edition — Screw-Locked LED Bottle Cap Engineering Cutaway (Poland Spring 26.7mm)",
        fontsize=14, fontweight="bold", color="#f0f6fc", y=0.97
    )

    # ------------------------------------------------------------------
    # LEFT PANEL: Y-Z Section (through +Y USB-C Port & -Y Optical Bore)
    # ------------------------------------------------------------------
    ax = axes[0]
    ax.set_facecolor("#161b22")
    # Plane normal = [1, 0, 0] -> u_axis = [0, 1, 0] (+Y is right!)
    plot_slice_yz(ax, body, "#58a6ff", plane_normal=[1, 0, 0], lw=1.6)
    plot_slice_yz(ax, lid, "#f2cc60", flip_z=True, flip_z_max=z_cap_top, plane_normal=[1, 0, 0], lw=1.6)
    plot_slice_yz(ax, btn, "#3fb950", flip_z=True, flip_z_max=z_cap_top + 0.5, plane_normal=[1, 0, 0], lw=1.5)

    # Draw Captive Ø27x1.5mm Clear FDA Food-Grade Silicone Barrier Disc (z = z_floor_bot - 1.5 .. z_floor_bot)
    ax.add_patch(Rectangle((-13.5, z_floor_bot - 1.5), 27.0, 1.5, fc="#56d4dd", ec="#a5f3fc", alpha=0.55, lw=1.2))
    ax.annotate("Clear FDA Silicone\nBarrier Disc (Ø27×1.5mm)\nCaptive above threads",
                xy=(12.5, z_floor_bot - 0.75), xytext=(17.5, 5.5),
                color="#a5f3fc", fontsize=7.8, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color="#56d4dd", lw=1.2))

    # Draw Circular Ø31.2mm FR-4 PCB (z = 20.9..22.5)
    ax.add_patch(Rectangle((-15.6, z_pcb_bot), 31.2, 1.6, fc="#1f6feb", ec="#79c0ff", alpha=0.85, lw=1.3))
    ax.text(-14.6, z_pcb_bot + 0.45, "Ø31.2mm Custom PCB", color="white", fontsize=7.5, fontweight="bold")

    # Draw HRO TYPE-C-31-M-12 Receptacle on PCB (+Y = 12.0 ± 3.65 -> 8.35..15.65, z = 22.5..25.76)
    ax.add_patch(Rectangle((8.35, z_pcb_top), 7.3, 3.26, fc="#8b949e", ec="#e6edf3", lw=1.1))
    ax.text(12.0, z_pcb_top + 1.15, "USB-C", color="#0d1117", fontsize=7.2, ha="center", fontweight="bold")
    # Annotate two-stage plug-boot recess
    ax.annotate("Two-stage USB-C\nboot recess (1.05mm\nto receptacle lip)",
                xy=(17.2, z_pcb_top + 1.65), xytext=(19.8, z_pcb_top + 6.5),
                color="#79c0ff", fontsize=8, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color="#79c0ff", lw=1.2))

    # Draw Dead-Center 8x8mm Latching Switch on PCB
    ax.add_patch(Rectangle((-4.0, z_pcb_top), 8.0, 8.2, fc="#30363d", ec="#8b949e", lw=1.1))
    ax.add_patch(Rectangle((-1.8, z_pcb_top + 8.2), 3.6, 4.6, fc="#58a6ff", ec="#c9d1d9", lw=1.0))
    ax.text(0.0, z_pcb_top + 3.6, "SW1\n8x8mm", color="white", fontsize=7.2, ha="center", fontweight="bold")

    # Draw Under-PCB 501220 / 601220 LiPo Battery (+Y half, sitting on 1.0mm pads -> z=15.7..20.7)
    ax.add_patch(Rectangle((0.5, z_floor_top + 1.0), 12.0, 5.0, fc="#d29922", ec="#f2cc60", alpha=0.85, lw=1.1))
    ax.text(6.5, z_floor_top + 3.0, "501220 LiPo\n(120mAh)", color="#0d1117", fontsize=7.2, ha="center", fontweight="bold")

    # Draw Downward 5mm LED (D3_TH) + Optional D3_SMD at y = -6.5mm over floor optical bore!
    ax.add_patch(Rectangle((-9.0, z_floor_top + 0.3), 5.0, 5.9, fc="#3fb950", ec="#7ee787", alpha=0.85, lw=1.1))
    ax.text(-6.5, z_floor_top + 2.8, "D3\nDown\nLED", color="#0d1117", fontsize=6.8, ha="center", va="center", fontweight="bold")
    # Downward glow cone shining through the clear silicone barrier disc into bottle!
    glow_down = Polygon([[-9.2, z_floor_bot - 1.5], [-3.8, z_floor_bot - 1.5], [-0.5, -2.5], [-12.5, -2.5]],
                        closed=True, fc="#3fb950", alpha=0.18, ec="none")
    ax.add_patch(glow_down)
    ax.text(-6.5, 4.5, "Bottle Lantern\nGlow Cone", color="#7ee787", fontsize=8, ha="center", fontweight="bold")

    # Upward glow arrows inside diffuser dome
    ax.annotate("", xy=(-9.5, z_cap_top + 1.8), xytext=(-9.5, z_pcb_top + 2.5),
                arrowprops=dict(arrowstyle="->", color="#7ee787", lw=2.0))
    ax.annotate("", xy=(9.5, z_cap_top + 1.8), xytext=(9.5, z_pcb_top + 2.5),
                arrowprops=dict(arrowstyle="->", color="#7ee787", lw=2.0))
    ax.text(-9.5, z_cap_top + 2.3, "Upward Dome Glow (D1/D2)", color="#7ee787", fontsize=8, ha="center", fontweight="bold")

    # Overall dimensions
    ax.annotate("", xy=(-22.5, 0.0), xytext=(-22.5, z_cap_top),
                arrowprops=dict(arrowstyle="<->", color="#f0f6fc", lw=1.2))
    ax.text(-23.2, z_cap_top / 2, f"{z_cap_top:.1f} mm\nTotal H", color="#f0f6fc", fontsize=8.5, ha="right", va="center", fontweight="bold")

    ax.set_title("Section A-A (Y–Z Plane): USB-C, LiPo Bay & FDA Silicone Barrier", color="#e6edf3", fontsize=10.5, pad=10)
    ax.set_xlabel("Y Axis (mm)  [−Y = Bottle Lantern Port  |  +Y = Side USB-C]", color="#8b949e")
    ax.set_ylabel("Z Height (mm)", color="#8b949e")
    ax.set_aspect("equal")
    ax.set_xlim(-27, 31)
    ax.set_ylim(-4, 42.5)
    ax.grid(True, color="#30363d", alpha=0.4, ls="--")
    ax.tick_params(colors="#8b949e")

    # ------------------------------------------------------------------
    # RIGHT PANEL: 30° Plane Section (cutting straight through an M2 Screw Boss!)
    # ------------------------------------------------------------------
    ax2 = axes[1]
    ax2.set_facecolor("#161b22")
    # Slice at angle 30° (normal = [-sin30, cos30, 0] -> u_axis = [cos30, sin30, 0])
    ang = math.radians(30.0)
    n30 = [-math.sin(ang), math.cos(ang), 0.0]
    plot_slice_yz(ax2, body, "#58a6ff", plane_normal=n30, lw=1.6)
    plot_slice_yz(ax2, lid, "#f2cc60", flip_z=True, flip_z_max=z_cap_top, plane_normal=n30, lw=1.6)
    plot_slice_yz(ax2, btn, "#3fb950", flip_z=True, flip_z_max=z_cap_top + 0.5, plane_normal=n30, lw=1.5)
    # Draw Captive Clear FDA Silicone Barrier Disc in Section B-B too!
    ax2.add_patch(Rectangle((-13.5, z_floor_bot - 1.5), 27.0, 1.5, fc="#56d4dd", ec="#a5f3fc", alpha=0.55, lw=1.2))

    # Draw PCB clipped by the 30° screw-boss notch at u = +16.5 - 2.75 = +13.75mm!
    ax2.add_patch(Rectangle((-15.6, z_pcb_bot), 15.6 + 13.75, 1.6, fc="#1f6feb", ec="#79c0ff", alpha=0.85, lw=1.3))
    # Draw Upward 0805 SMD LEDs D1/D2 on PCB
    ax2.add_patch(Rectangle((-10.6, z_pcb_top), 2.0, 1.1, fc="#3fb950", ec="#7ee787", lw=1.0))
    ax2.add_patch(Rectangle((+8.6, z_pcb_top), 2.0, 1.1, fc="#3fb950", ec="#7ee787", lw=1.0))

    # Draw Stainless M2x8mm DIN 965 Flush Countersunk Screw at u = +16.5mm (z = z_cap_top down to z_cap_top - 8.0)
    u_scr = 16.5
    screw_head = Polygon([
        [u_scr - 1.9, z_cap_top - 0.15],
        [u_scr + 1.9, z_cap_top - 0.15],
        [u_scr + 1.0, z_cap_top - 1.2],
        [u_scr - 1.0, z_cap_top - 1.2],
    ], closed=True, fc="#d0d7de", ec="#ffffff", lw=1.1, zorder=5)
    screw_shaft = Rectangle((u_scr - 1.0, z_cap_top - 8.15), 2.0, 7.0, fc="#8b949e", ec="#e6edf3", lw=1.0, zorder=5)
    ax2.add_patch(screw_head)
    ax2.add_patch(screw_shaft)

    ax2.annotate("Flush M2×8mm Stainless\nCountersunk Screw\n(3× at 30° / 150° / 270°)",
                 xy=(u_scr + 0.8, z_cap_top - 0.6), xytext=(4.5, z_cap_top + 2.8),
                 color="#f0f6fc", fontsize=8.5, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color="#f2cc60", lw=1.4))

    ax2.annotate("PCB Edge Notch keys\naround Screw Boss\n(Zero Rotation!)",
                 xy=(14.1, z_pcb_bot + 0.8), xytext=(1.5, z_pcb_bot - 5.2),
                 color="#79c0ff", fontsize=8, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color="#79c0ff", lw=1.2))

    ax2.annotate("", xy=(-19.3, -2.2), xytext=(19.3, -2.2),
                 arrowprops=dict(arrowstyle="<->", color="#f0f6fc", lw=1.2))
    ax2.text(0.0, -3.5, "Ø38.6 mm Outer Diameter  (Compact Commercial Profile)", color="#f0f6fc", fontsize=8.5, ha="center", fontweight="bold")

    ax2.set_title("Section B-B (30° Plane): Flush M2 Screw-Lock Boss & Keyed PCB Shelf", color="#e6edf3", fontsize=10.5, pad=10)
    ax2.set_xlabel("Radial Axis at 30° (mm)  [M2 Boss at R = +16.5 mm]", color="#8b949e")
    ax2.set_ylabel("Z Height (mm)", color="#8b949e")
    ax2.set_aspect("equal")
    ax2.set_xlim(-25, 25)
    ax2.set_ylim(-5, 41)
    ax2.grid(True, color="#30363d", alpha=0.4, ls="--")
    ax2.tick_params(colors="#8b949e")

    out_path = os.path.join(ARTIFACT_DIR, "commercial_pcb_cap_blueprint.png")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(out_path, dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Saved blueprint -> {out_path}")


def add_mesh_3d(ax, mesh: trimesh.Trimesh, color, alpha=0.98, z_offset=0.0, flip_z=False):
    m = mesh.copy()
    if flip_z:
        zmax = m.bounds[1][2]
        m.apply_scale([1.0, 1.0, -1.0])
        m.apply_translation([0.0, 0.0, zmax])
    m.apply_translation([0.0, 0.0, z_offset])

    verts = m.vertices[m.faces]
    v0, v1, v2 = verts[:, 0], verts[:, 1], verts[:, 2]
    normals = np.cross(v1 - v0, v2 - v0)
    norms = np.linalg.norm(normals, axis=1, keepdims=True) + 1e-9
    normals = normals / norms
    light = np.array([0.45, 0.55, 0.70])
    light /= np.linalg.norm(light)
    intensity = np.clip(0.38 + 0.62 * np.abs(normals @ light), 0.25, 1.0)
    base_rgb = np.array(matplotlib.colors.to_rgb(color))
    fcolors = np.zeros((len(verts), 4))
    fcolors[:, :3] = base_rgb[None, :] * intensity[:, None]
    fcolors[:, 3] = alpha
    poly = Poly3DCollection(verts, facecolors=fcolors, edgecolors="none", linewidths=0.0, shade=False)
    ax.add_collection3d(poly)


def render_commercial_3d_exploded():
    body = trimesh.load(os.path.join(STL_DIR, "Commercial_01_Cap_Body_PolandSpring_26_7mm.stl"))
    lid = trimesh.load(os.path.join(STL_DIR, "Commercial_02_ScrewLock_Diffuser_Lid.stl"))
    btn = trimesh.load(os.path.join(STL_DIR, "Commercial_03_Button_Cap.stl"))

    # Create a notched circular PCB prism with USB-C & 8x8mm switch blocks for the 3D exploded render
    import sys
    sys.path.insert(0, "/home/antigravity/led_bottle_cap")
    from generate_caps import cyl, box
    pcb_m = cyl(1.6, 15.6, 15.6, 0.0, 96)
    for ang_deg in [30.0, 150.0, 270.0]:
        rad = math.radians(ang_deg)
        pcb_m = pcb_m - cyl(3.0, 2.75, 2.75, -0.5, 32).translate([16.5 * math.cos(rad), 16.5 * math.sin(rad), 0.0])
    pcb_m = pcb_m + box(8.94, 7.3, 3.26, center_xy=True, z0=1.5).translate([0.0, 12.0, 0.0])
    pcb_m = pcb_m + box(8.0, 8.0, 8.2, center_xy=True, z0=1.5)
    pcb_mesh = pcb_m.to_mesh()
    pcb_tm = trimesh.Trimesh(vertices=np.asarray(pcb_mesh.vert_properties)[:, :3], faces=np.asarray(pcb_mesh.tri_verts))

    fig = plt.figure(figsize=(13.5, 8.2), facecolor="#0d1117")
    ax = fig.add_axes([0.02, 0.04, 0.62, 0.88], projection="3d", facecolor="#0d1117")

    # Exploded vertical stack — render 100% of triangles (solid watertight surfaces!)
    add_mesh_3d(ax, body, "#4a90d9", alpha=1.0, z_offset=0.0, flip_z=False)
    add_mesh_3d(ax, pcb_tm, "#2ea043", alpha=1.0, z_offset=38.0, flip_z=False)
    add_mesh_3d(ax, lid, "#e3b341", alpha=0.88, z_offset=55.0, flip_z=True)
    add_mesh_3d(ax, btn, "#7ee787", alpha=1.0, z_offset=69.0, flip_z=True)

    ax.set_xlim(-24, 24)
    ax.set_ylim(-24, 24)
    ax.set_zlim(-2, 76)
    ax.set_box_aspect((48, 48, 78))
    ax.view_init(elev=22, azim=52)
    ax.set_axis_off()

    # Clean right-hand legend panel (zero overlap with 3D meshes!)
    fig.text(0.50, 0.94, "Commercial PCB Edition — 4-Part Exploded Assembly (Bambu A1 + JLCPCB SMT)",
             ha="center", color="#f0f6fc", fontsize=14, fontweight="bold")

    callouts = [
        (0.80, "#7ee787", "4. Captive Push-Button Cap",
         "• Snap-retained Ø12mm plunger\n• Presses dead-center 8×8mm switch stem"),
        (0.62, "#f2cc60", "3. Flush M2 Screw-Lock Diffuser Lid",
         "• 3× M2×8mm DIN 965 flush countersinks (30°/150°/270°)\n• 1.6mm frosted PETG diffuser wall • Zero supports"),
        (0.42, "#3fb950", "2. Ø31.2mm Custom SMT PCB (JLCPCB)",
         "• Drops straight onto keyed 3-boss internal shelf\n• Onboard USB-C 16P, TP4054 (100mA), SW1 & Dual-Glow LEDs"),
        (0.20, "#58a6ff", "1. Screw-Locked Cap Body (3 Thread Standards)",
         "• Two-stage USB-C boot recess (fits chunky cables)\n• Integrated full-height M2 bosses + floor optical bore\n• Available in Poland Spring 26.7mm, PCO 1881 28mm, 29/25"),
    ]
    for y_pos, col, title, desc in callouts:
        fig.text(0.62, y_pos, title, color=col, fontsize=11.5, fontweight="bold", va="top")
        fig.text(0.62, y_pos - 0.032, desc, color="#c9d1d9", fontsize=9.2, va="top", linespacing=1.45)

    out_path = os.path.join(ARTIFACT_DIR, "commercial_cap_3d_preview.png")
    plt.savefig(out_path, dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Saved 3D exploded preview -> {out_path}")


def render_svg_to_png(svg_path: str, png_path: str):
    """Use headless Google Chrome to rasterize KiCad SVGs cleanly at high DPI."""
    html_path = png_path + ".html"
    with open(svg_path, "r", encoding="utf-8") as f:
        svg_content = f.read()
    html = f"""<!DOCTYPE html>
<html><head><style>
html, body {{ margin: 0; padding: 0; width: 1000px; height: 1000px; background: #ffffff;
  display: flex; align-items: center; justify-content: center; overflow: hidden; }}
svg {{ width: 920px; height: 920px; }}
</style></head><body>{svg_content}</body></html>"""
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    subprocess.run([
        "/usr/bin/google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu",
        "--window-size=1000,1000", f"--screenshot={png_path}", f"file://{html_path}"
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.remove(html_path)


def render_pcb_preview():
    top_raw = os.path.join(PCB_DIR, "_tmp_top.png")
    bot_raw = os.path.join(PCB_DIR, "_tmp_bot.png")
    render_svg_to_png(os.path.join(PCB_DIR, "pcb_top.svg"), top_raw)
    render_svg_to_png(os.path.join(PCB_DIR, "pcb_bottom.svg"), bot_raw)

    im_top = Image.open(top_raw)
    im_bot = Image.open(bot_raw)

    fig, axes = plt.subplots(1, 2, figsize=(15, 7.6), facecolor="#0d1117")
    fig.suptitle(
        "Commercial Circular PCB (Ø31.2mm, 2-Layer FR-4) — KiCad 7 DRC Verified (0 Errors, 0 Unconnected Nets)",
        fontsize=13.5, fontweight="bold", color="#f0f6fc", y=0.97
    )

    axes[0].imshow(im_top)
    axes[0].set_title("TOP LAYER (F.Cu + Silkscreen + Edge.Cuts)\nUSB-C 16P • TP4054 (100mA) • 8×8mm SW1 • D1/D2 Upward LEDs",
                      color="#79c0ff", fontsize=10.5, pad=10, fontweight="bold")
    axes[0].axis("off")

    axes[1].imshow(im_bot)
    axes[1].set_title("BOTTOM LAYER (B.Cu Mirrored + Solid GND Plane)\nThermal Ground Pour • VBUS Bridge • Optional D3_SMD Downward LED",
                      color="#7ee787", fontsize=10.5, pad=10, fontweight="bold")
    axes[1].axis("off")

    # Footer specs banner
    fig.text(
        0.5, 0.025,
        "JLCPCB Ready: Gerber_LED_BottleCap_v1.zip + BOM_JLCPCB.csv + CPL_JLCPCB.csv  |  Recommended Finish: White Solder Mask (Maximizes LED Reflection)  |  1.6mm FR-4",
        ha="center", color="#d29922", fontsize=9.5, fontweight="bold"
    )

    out_path = os.path.join(ARTIFACT_DIR, "commercial_pcb_layout_preview.png")
    plt.tight_layout(rect=[0.01, 0.05, 0.99, 0.93])
    plt.savefig(out_path, dpi=170, facecolor=fig.get_facecolor())
    plt.close(fig)

    os.remove(top_raw)
    os.remove(bot_raw)
    print(f"Saved PCB layout preview -> {out_path}")


if __name__ == "__main__":
    validate_meshes()
    render_commercial_blueprint()
    render_commercial_3d_exploded()
    render_pcb_preview()
