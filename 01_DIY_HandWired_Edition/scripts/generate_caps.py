#!/usr/bin/env python3
"""
Lightening in a Bottle Cap — Parametric 3D Printable Generator (Bambu Lab A1)
=============================================================================
Generates watertight, manifold STL and Bambu Studio 3MF files for two
dual-glow (downward bottle-lantern + upward translucent-dome) LED bottle
cap variants across three common water-bottle thread standards:

  Variants:
    1. USBC_LiPo   : Rechargeable 3.7V LiPo (502025 / 602020 / 501525)
                     + Mini USB-C Charger (16x12mm TP4057 or 10x6mm TP4054)
                     + Dead-center 8x8mm Self-Locking Push Button
                     + Dual-Glow 5mm LEDs (1 downward + up to 2 upward)
    2. CR2032_Slim : Ultra-slim replaceable CR2032 coin cell (bare or holder)
                     + Dead-center 8x8mm Self-Locking Push Button
                     + Dual-Glow 5mm LEDs (1 downward + up to 2 upward)

  Bottle Thread Standards:
    - PolandSpring_26_7mm : 26.7mm US Flatwater (PCF-26P / GME 30.23, 3-start)
    - PCO1881_28mm        : Standard 28mm PCO 1881 (Smartwater, Dasani, soda, 1-start)
    - StillWater_29_25    : Modern lightweight 29/25 (GME 30.26, 3-start)

  Also generates:
    - Thread_Test_Rings (3 quick 10-minute fit-check rings with embossed notches)

All parts are engineered for support-free FDM printing on a Bambu Lab A1
(0.4 mm nozzle, 0.16 mm layer height).
"""

import os
import math
import zipfile
import xml.etree.ElementTree as ET
import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

# =============================================================================
# GLOBAL TUNABLE PARAMETERS (adjust here if fine-tuning fit on your printer)
# =============================================================================
FDM_THREAD_CLEARANCE = 0.45   # Diametral clearance for bottle threads (mm)
LID_THREAD_CLEARANCE = 0.35   # Diametral clearance between cap body & diffuser lid (mm)
SILICONE_DISC_SEAT_H = 1.40   # Extra unthreaded ceiling pocket for snap-in 1.5mm Clear FDA Silicone Barrier Disc
CIRCLE_SEGMENTS = 96          # Smooth circular resolution for Bambu A1
THREAD_SEGMENTS = 72          # Angular segments per 360 deg of thread

# Bottle neck finish definitions (nominal PET neck dimensions in mm)
BOTTLE_THREADS = {
    "PolandSpring_26_7mm": {
        "label": "Poland Spring 16.9oz (26.7mm US / PCF-26P, 3-Start)",
        "neck_major": 26.90,      # Covers 26.67-27.10mm US flatwater necks
        "neck_minor": 24.95,
        "lead": 6.35,             # 0.250" lead across 3 starts (2.117mm spacing)
        "starts": 3,
        "turns": 0.65,            # ~234 deg per start
        "skirt_h": 11.5,
        "skirt_od": 33.2,
        "seal_bore": 21.8,        # Bottle mouth ID (~21.7mm)
        "h_crest": 0.35,
        "h_base": 1.85,
        "test_notches": 1,        # 1 notch on test ring
    },
    "PCO1881_28mm": {
        "label": "Standard 28mm PCO 1881 (Smartwater / Dasani / Soda, 1-Start)",
        "neck_major": 27.40,
        "neck_minor": 25.00,
        "lead": 2.70,             # 2.70mm single-start pitch
        "starts": 1,
        "turns": 1.95,            # ~700 deg full engagement
        "skirt_h": 12.5,
        "skirt_od": 33.6,
        "seal_bore": 21.8,
        "h_crest": 0.38,
        "h_base": 2.30,
        "test_notches": 2,        # 2 notches on test ring
    },
    "StillWater_29_25": {
        "label": "Lightweight 29/25 Still Water (GME 30.26, 3-Start)",
        "neck_major": 29.40,
        "neck_minor": 27.45,
        "lead": 6.33,             # 6.33mm lead across 3 starts (2.11mm spacing)
        "starts": 3,
        "turns": 0.65,
        "skirt_h": 10.8,
        "skirt_od": 35.0,
        "seal_bore": 24.8,
        "h_crest": 0.35,
        "h_base": 1.85,
        "test_notches": 3,        # 3 notches on test ring
    },
}

# =============================================================================
# MANIFOLD GEOMETRY PRIMITIVES & HELPERS
# =============================================================================

def to_trimesh(m: Manifold) -> trimesh.Trimesh:
    mesh_data = m.to_mesh()
    verts = np.asarray(mesh_data.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh_data.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=tris, process=False)
    return tm


def from_verts_faces(verts: np.ndarray, faces: np.ndarray) -> Manifold:
    verts_f32 = np.ascontiguousarray(verts, dtype=np.float32)
    faces_u32 = np.ascontiguousarray(faces, dtype=np.uint32)
    m = Manifold(Mesh(vert_properties=verts_f32, tri_verts=faces_u32))
    return m


def cyl(h: float, r_bottom: float, r_top: float = None, z0: float = 0.0, segs: int = CIRCLE_SEGMENTS) -> Manifold:
    if r_top is None:
        r_top = r_bottom
    c = Manifold.cylinder(h, r_bottom, r_top, segs)
    if z0 != 0.0:
        c = c.translate([0.0, 0.0, z0])
    return c


def box(sx: float, sy: float, sz: float, center_xy: bool = True, z0: float = 0.0) -> Manifold:
    b = Manifold.cube([sx, sy, sz], center=False)
    tx = -sx / 2.0 if center_xy else 0.0
    ty = -sy / 2.0 if center_xy else 0.0
    return b.translate([tx, ty, z0])


def ring(h: float, r_out: float, r_in: float, z0: float = 0.0, segs: int = CIRCLE_SEGMENTS) -> Manifold:
    return cyl(h, r_out, r_out, z0, segs) - cyl(h + 0.4, r_in, r_in, z0 - 0.2, segs)


def stadium_prism_y(width_x: float, height_z: float, depth_y: float, y0: float, z_center: float) -> Manifold:
    """Pill-shaped cutout along Y axis (for clean USB-C port opening)."""
    r = height_z / 2.0
    straight = max(0.01, width_x - 2.0 * r)
    # Build cylinder along Z, rotate 90 deg around X so it lies along Y
    c1 = Manifold.cylinder(depth_y, r, r, 32).rotate([-90, 0, 0]).translate([-straight / 2.0, y0, z_center])
    c2 = Manifold.cylinder(depth_y, r, r, 32).rotate([-90, 0, 0]).translate([+straight / 2.0, y0, z_center])
    mid = Manifold.cube([straight, depth_y, height_z], center=False).translate([-straight / 2.0, y0, z_center - r])
    return c1 + c2 + mid


def helical_thread_solid(
    r_base: float,
    r_tip: float,
    lead: float,
    starts: int,
    turns: float,
    z_start: float,
    h_base: float,
    h_crest: float,
    internal: bool = True,
    segs_per_turn: int = THREAD_SEGMENTS,
    fade_deg: float = 35.0,
) -> Manifold:
    """
    Constructs a strictly watertight multi-start helical thread solid using a
    6-vertex FDM-printable buttress cross-section:
      - Embedded 0.45mm rectangular anchor inside the parent wall (clean boolean)
      - Exposed LOWER flank sloped at <=45 deg so concave internal threads print
        with ZERO sagging, ZERO stringing across the bore, and ZERO nozzle clips!
      - Crisp upper locking flank for firm bottle engagement.
    Right-hand helix: as theta increases (CCW from +Z), z increases.
    """
    all_threads = None
    total_angle = turns * 2.0 * math.pi
    n_steps = max(24, int(round(turns * segs_per_turn)))
    fade_rad = math.radians(fade_deg)

    # Wall surface sits 0.45mm inside r_base (where thread actually emerges into air)
    r_wall = (r_base - 0.45) if internal else (r_base + 0.45)

    for s in range(starts):
        phase = s * (2.0 * math.pi / starts)
        rings = []
        for i in range(n_steps + 1):
            frac = i / n_steps
            ang = frac * total_angle
            theta = phase + ang
            zc = z_start + (ang / (2.0 * math.pi)) * lead

            # Smooth radial lead-in / lead-out ramp (fades into r_wall cleanly!)
            if ang < fade_rad:
                env = 0.02 + 0.98 * (0.5 - 0.5 * math.cos(math.pi * ang / fade_rad))
            elif (total_angle - ang) < fade_rad:
                rem = total_angle - ang
                env = 0.02 + 0.98 * (0.5 - 0.5 * math.cos(math.pi * rem / fade_rad))
            else:
                env = 1.0

            r_t = r_wall + (r_tip - r_wall) * env
            radial_run = abs(r_wall - r_t)
            hc = h_crest * (0.40 + 0.60 * env)
            hb = max(hc + 0.45, h_base * (0.45 + 0.55 * env))

            # True <=45 deg exposed lower flank: vertical rise >= 1.02 * radial_run!
            dz_bot = min(radial_run * 1.02 + 0.05, hb - hc - 0.28)
            dz_top = max(0.28, hb - hc - dz_bot)
            z_cb = zc - hc * 0.5
            z_ct = zc + hc * 0.5
            z_wb = z_cb - dz_bot
            z_wt = z_ct + dz_top

            ct, st = math.cos(theta), math.sin(theta)
            if internal:
                # r_base > r_wall > r_t (protrudes inward from wall)
                pts = [
                    (r_base * ct, r_base * st, z_wb),
                    (r_base * ct, r_base * st, z_wt),
                    (r_wall * ct, r_wall * st, z_wt),
                    (r_t * ct,    r_t * st,    z_ct),
                    (r_t * ct,    r_t * st,    z_cb),
                    (r_wall * ct, r_wall * st, z_wb),
                ]
            else:
                # r_base < r_wall < r_t (protrudes outward from core)
                pts = [
                    (r_base * ct, r_base * st, z_wb),
                    (r_wall * ct, r_wall * st, z_wb),
                    (r_t * ct,    r_t * st,    z_cb),
                    (r_t * ct,    r_t * st,    z_ct),
                    (r_wall * ct, r_wall * st, z_wt),
                    (r_base * ct, r_base * st, z_wt),
                ]
            rings.append(pts)

        n_v = 6
        verts = np.array(rings, dtype=np.float64).reshape(-1, 3)
        faces = []
        # Side quads
        for i in range(n_steps):
            b0 = i * n_v
            b1 = (i + 1) * n_v
            for k in range(n_v):
                kn = (k + 1) % n_v
                v00 = b0 + k
                v01 = b0 + kn
                v10 = b1 + k
                v11 = b1 + kn
                faces.append([v00, v10, v11])
                faces.append([v00, v11, v01])

        # Start cap (convex 6-gon fan from vertex 0)
        for k in range(1, n_v - 1):
            faces.append([0, k, k + 1])
        # End cap
        e = n_steps * n_v
        for k in range(1, n_v - 1):
            faces.append([e + 0, e + k + 1, e + k])

        faces_arr = np.array(faces, dtype=np.int64)
        tm_check = trimesh.Trimesh(vertices=verts, faces=faces_arr, process=False)
        if tm_check.volume < 0:
            faces_arr = faces_arr[:, ::-1]

        m_part = from_verts_faces(verts, faces_arr)
        all_threads = m_part if all_threads is None else (all_threads + m_part)

    return all_threads


def add_knurl_ribs(body: Manifold, r_outer: float, z0: float, z1: float, count: int = 24, rib_depth: float = 0.45, rib_w: float = 1.0) -> Manifold:
    """Adds clean vertical rounded grip flutes around the outer perimeter."""
    h = z1 - z0
    r_rib = rib_w * 0.5
    # Tapered ends so zero overhang when printing!
    taper = min(0.8, h * 0.15)
    rib_core = cyl(h - 2 * taper, r_rib, r_rib, z0 + taper, 12)
    rib_bot = cyl(taper, 0.05, r_rib, z0, 12)
    rib_top = cyl(taper, r_rib, 0.05, z1 - taper, 12)
    single_rib = rib_core + rib_bot + rib_top

    ribs = None
    for i in range(count):
        ang = i * (360.0 / count)
        rad = math.radians(ang)
        cx = (r_outer + rib_depth - r_rib) * math.cos(rad)
        cy = (r_outer + rib_depth - r_rib) * math.sin(rad)
        r_inst = single_rib.translate([cx, cy, 0.0])
        ribs = r_inst if ribs is None else (ribs + r_inst)
    return body + ribs


# =============================================================================
# SHARED SPEC BUILDER FOR BOTH VARIANTS
# =============================================================================

def get_variant_spec(variant: str) -> dict:
    if variant == "USBC_LiPo":
        return {
            "name": "USBC_LiPo",
            "head_od": 38.0,        # Outer diameter of electronics head
            "head_id": 33.6,        # Inner diameter (2.2mm sturdy walls)
            "floor_t": 1.8,         # Solid barrier floor thickness
            "battery_h": 6.0,       # Layer 1: LiPo (502025/602020/501525) + 1.0mm LED wire channel
            "charger_h": 5.4,       # Layer 2: Mini USB-C charger shelf (16x12 TP4057 or 10x6 TP4054) + pin room
            "has_usbc": True,
            "lid_thread_major": 35.0,
            "lid_thread_minor": 33.4,
            "lid_thread_lead": 7.5,
            "lid_thread_starts": 3,
            "lid_thread_h": 5.2,
            "up_led_x": 9.6,        # Upward 5mm LED centers at x = +/- 9.6mm
        }
    elif variant == "CR2032_Slim":
        return {
            "name": "CR2032_Slim",
            "head_od": 35.0,        # Ultra-slim outer diameter!
            "head_id": 30.8,        # Inner diameter (2.1mm walls)
            "floor_t": 1.8,
            "battery_h": 6.5,       # CR2032 bare (3.2mm) or holder (4.2mm) + 1.0mm wire channel + switch pin room
            "charger_h": 0.0,
            "has_usbc": False,
            "lid_thread_major": 32.2,
            "lid_thread_minor": 30.6,
            "lid_thread_lead": 7.5,
            "lid_thread_starts": 3,
            "lid_thread_h": 5.0,
            "up_led_x": 8.8,        # Upward 5mm LED centers at x = +/- 8.8mm
        }
    else:
        raise ValueError(f"Unknown variant: {variant}")


# =============================================================================
# PART 1: CAP BODY (Threaded Bottle Base + Watertight Floor + Electronics Bay)
# =============================================================================

def build_cap_body(thread_key: str, variant: str) -> Manifold:
    t = BOTTLE_THREADS[thread_key]
    v = get_variant_spec(variant)

    orig_skirt_h = t["skirt_h"]
    skirt_h = orig_skirt_h + SILICONE_DISC_SEAT_H  # Captive seat at top of cavity for 1.5mm Clear FDA Silicone Disc!
    r_skirt_out = t["skirt_od"] / 2.0
    r_head_out = v["head_od"] / 2.0
    r_head_in = v["head_id"] / 2.0

    # Female bottle thread radii (with FDM clearance)
    r_bt_major = (t["neck_major"] + FDM_THREAD_CLEARANCE) / 2.0
    r_bt_minor = (t["neck_minor"] + FDM_THREAD_CLEARANCE) / 2.0
    r_bt_bore = r_bt_major + 0.15  # Slight clearance behind thread root

    z_floor_bot = skirt_h
    z_floor_top = skirt_h + v["floor_t"]
    z_tray_ledge = z_floor_top + v["battery_h"] + v["charger_h"]
    # Body rim sits 8.2mm above tray ledge to house 8x8mm switch + internal lid thread
    z_body_top = z_tray_ledge + 8.6

    # 1) Outer shell: skirt -> 45 deg flare -> upper electronics head
    flare_h = max(1.8, (r_head_out - r_skirt_out) * 1.15)
    z_flare_bot = skirt_h - 0.5
    z_flare_top = z_flare_bot + flare_h

    # Flat full-width base at Z=0 for rock-solid Bambu A1 Textured PEI bed adhesion (>2.2mm contact ring!)
    outer_skirt = cyl(z_flare_bot + 0.1, r_skirt_out, r_skirt_out, 0.0)
    outer_flare = cyl(flare_h + 0.1, r_skirt_out, r_head_out, z_flare_bot)
    outer_head = (
        cyl(z_body_top - z_flare_top - 0.6, r_head_out, r_head_out, z_flare_top)
        + cyl(0.6, r_head_out, r_head_out - 0.5, z_body_top - 0.6)
    )
    body = outer_skirt + outer_flare + outer_head

    # Add tactile grip ribs on the lower threaded skirt (and subtle grip on upper head)
    body = add_knurl_ribs(body, r_skirt_out, 1.0, z_flare_bot - 0.5, count=24, rib_depth=0.45, rib_w=1.1)

    # 2) Hollow out lower bottle-neck cavity (Z = 0 to z_floor_bot)
    # Crisp 0.25mm entry lead-in guides bottle threads smoothly while preserving >2.2mm bed contact ring!
    bottle_cavity = (
        cyl(0.55, r_bt_bore + 0.25, r_bt_bore, -0.1)
        + cyl(z_floor_bot - 0.35, r_bt_bore, r_bt_bore, 0.40)
    )
    body = body - bottle_cavity

    # Add internal bottle threads (positioned below the 2.0-2.3mm silicone disc ceiling pocket so the top thread
    # acts as a built-in snap-retainer lip keeping the Clear FDA Silicone Disc captively locked inside!)
    thread_sweep_h = t["turns"] * t["lead"]
    z_bt_start = max(1.6, orig_skirt_h - thread_sweep_h - 1.8)
    bt_threads = helical_thread_solid(
        r_base=r_bt_bore + 0.45,
        r_tip=r_bt_minor,
        lead=t["lead"],
        starts=t["starts"],
        turns=t["turns"],
        z_start=z_bt_start,
        h_base=t["h_base"],
        h_crest=t["h_crest"],
        internal=True,
    )
    # Clip threads cleanly inside bottle cavity Z bounds (leaving top 1.6mm+ unthreaded for silicone disc!)
    bt_clip = cyl(z_floor_bot - 1.65 - 0.8, r_skirt_out + 1.0, r_skirt_out + 1.0, 0.8)
    body = body + (bt_threads ^ bt_clip)

    # 3) Hollow out upper electronics bay (from z_floor_top up to z_body_top)
    # Lower bay (battery + charger) has radius r_head_in
    # Upper lid-thread zone (from z_tray_ledge + 2.4 up to z_body_top) widens to r_lid_major
    r_lid_major = v["lid_thread_major"] / 2.0
    r_lid_minor = v["lid_thread_minor"] / 2.0
    z_lid_zone_bot = z_tray_ledge + 2.6

    # Main lower electronics chamber
    elec_lower = cyl(z_lid_zone_bot - z_floor_top + 0.2, r_head_in, r_head_in, z_floor_top)
    # 45 deg transition bevel up to lid thread bore
    bevel_h = max(0.8, r_lid_major - r_head_in + 0.2)
    elec_bevel = cyl(bevel_h, r_head_in, r_lid_major + 0.15, z_lid_zone_bot)
    # Upper lid-thread bore
    elec_upper = cyl(z_body_top - z_lid_zone_bot + 1.0, r_lid_major + 0.15, r_lid_major + 0.15, z_lid_zone_bot + bevel_h - 0.1)
    # Top lead-in chamfer for easy lid threading
    elec_top_chamfer = cyl(0.9, r_lid_major + 0.15, r_lid_major + 0.9, z_body_top - 0.8)

    body = body - (elec_lower + elec_bevel + elec_upper + elec_top_chamfer)

    # 4) Center Downward 5mm LED Optical Port in the Watertight Barrier Floor
    # - Ø5.30mm main bore starts 0.48mm above z_floor_bot (leaves a crisp 3-layer 0.48mm
    #   sacrificial print-in-place bridge membrane at 0.16mm layer height so Bambu A1 bridges
    #   rigid and flat with ZERO supports and ZERO drooping! Poke/twist out cleanly with a
    #   screwdriver or 5mm drill bit after printing — or leave intact in clear PETG!)
    # - Ø6.20mm x 1.0mm counterbore at top of floor seats the 5mm LED flange cleanly.
    led_bore = cyl(v["floor_t"] + 0.2, 5.30 / 2.0, 5.30 / 2.0, z_floor_bot + 0.48)
    led_flange_seat = cyl(1.2, 6.20 / 2.0, 6.20 / 2.0, z_floor_top - 0.95)
    body = body - led_bore - led_flange_seat

    # 5) Internal Features: Battery Standoffs, Cradle, Charger Shelf & Tray Ledge
    if v["has_usbc"]:
        # Two raised 1.0mm battery support rails at x = +/- 8.5mm so downward LED leads
        # pass freely under the LiPo pouch without pinching.
        for sx in (-8.5, 8.5):
            rail = box(2.0, 22.0, 1.0, center_xy=True, z0=z_floor_top - 0.1)
            rail = rail.translate([sx, 0.0, 0.0])
            # Clip neatly inside inner cylinder
            body = body + (rail ^ cyl(1.5, r_head_in + 0.2, r_head_in + 0.2, z_floor_top - 0.2))

        # Mini USB-C Charger Support Pedestals on +Y side (Z = z_floor_top .. z_chg)
        # Grounded 100% solidly down to z_floor_top -> ZERO mid-air cantilever, ZERO overhangs!
        # Positioned at y = +9.8..+17.2 so a 502025 LiPo (25x20mm) still drops cleanly in y = -11..+9.0!
        z_chg = z_floor_top + v["battery_h"]
        shelf_clip = cyl(v["battery_h"] + 3.0, r_head_in + 0.3, r_head_in + 0.3, z_floor_top - 0.3)
        for side in (-1, 1):
            x_in = side * 6.35
            x_out = side * (r_head_in + 0.3)
            x0, x1 = min(x_in, x_out), max(x_in, x_out)
            ledge_w = x1 - x0
            # Solid vertical pedestal straight up from the barrier floor (0.0mm overhang!)
            pedestal = box(ledge_w, 7.6, v["battery_h"] + 0.2, center_xy=False, z0=z_floor_top - 0.2).translate([x0, 9.8, 0.0])
            # Outer side guide lip (1.8mm tall above z_chg) sits directly on top of pedestal to center 12mm charger
            guide_x = side * (6.35 + 1.0)
            guide = box(2.0, 7.2, 2.0, center_xy=True, z0=z_chg - 0.2).translate([guide_x, 13.4, 0.0])
            body = body + ((pedestal + guide) ^ shelf_clip)

        # USB-C Port Cutout in +Y Outer Wall (9.8mm wide x 4.4mm tall pill opening)
        # Bottom of port cutout aligns just above z_chg (+0.3mm for PCB bottom clearance)
        usbc_cut = stadium_prism_y(
            width_x=9.8,
            height_z=4.4,
            depth_y=5.0,
            y0=r_head_in - 1.0,
            z_center=z_chg + 2.5,
        )
        body = body - usbc_cut

    else:
        # CR2032_Slim: Circular battery cradle wall (ID 24.4mm fits bare CR2032 OR low-profile PCB holder)
        # with 2 opposite thumb/wire slots and 1.0mm raised support pads clearing the LED leads!
        cr_ring = ring(3.6, r_head_in + 0.2, 24.4 / 2.0, z_floor_top - 0.1)
        # Cut two wide wire/finger relief slots at X = +/- 14mm
        slot_cut = box(36.0, 9.0, 5.0, center_xy=True, z0=z_floor_top - 0.2)
        cr_ring = cr_ring - slot_cut
        body = body + (cr_ring ^ cyl(4.5, r_head_in + 0.2, r_head_in + 0.2, z_floor_top - 0.2))

        # Raised 1.0mm floor ring at R = 7.0..10.5mm to support CR2032 above downward LED leads
        pad_ring = ring(1.0, 10.5, 7.0, z_floor_top - 0.1) - box(4.5, 24.0, 2.0, center_xy=True, z0=z_floor_top - 0.2)
        body = body + pad_ring

    # 6) Tray Support Ledge (continuous 45-deg cantilevered wall taper -> ZERO horizontal overhang!)
    tab_r_in = r_head_in - 1.35
    ledge_ring = (
        cyl(1.4, r_head_in + 0.2, r_head_in + 0.2, z_tray_ledge - 1.4)
        - cyl(1.45, r_head_in + 0.05, tab_r_in, z_tray_ledge - 1.42)
    )
    # Keep USB-C port area completely clear on +Y
    if v["has_usbc"]:
        ledge_ring = ledge_ring - box(12.8, 8.0, 3.0, center_xy=True, z0=z_tray_ledge - 2.0).translate([0.0, r_head_in - 1.5, 0.0])
    # Small anti-rotation key tab on -Y wall (sits directly on top of tray ledge -> zero overhang!)
    key_tab = box(2.4, 1.8, 1.6, center_xy=True, z0=z_tray_ledge - 0.1).translate([0.0, -(r_head_in - 0.4), 0.0])
    body = body + ((ledge_ring + key_tab) ^ cyl(4.5, r_head_in + 0.2, r_head_in + 0.2, z_tray_ledge - 2.0))

    # 7) Internal Coarse 3-Start Lid Thread (near top of Cap Body)
    z_lt_start = z_lid_zone_bot + bevel_h + 0.1
    lt_turns = (v["lid_thread_h"] - 1.2) / v["lid_thread_lead"]
    lid_threads_in = helical_thread_solid(
        r_base=r_lid_major + 0.45,
        r_tip=r_lid_minor,
        lead=v["lid_thread_lead"],
        starts=v["lid_thread_starts"],
        turns=max(0.50, lt_turns),
        z_start=z_lt_start,
        h_base=2.05,
        h_crest=0.45,
        internal=True,
    )
    lt_clip = cyl(z_body_top - z_lt_start - 0.5, r_head_out - 0.4, r_head_out - 0.4, z_lt_start)
    body = body + (lid_threads_in ^ lt_clip)

    return body


# =============================================================================
# PART 2: DROP-IN SWITCH & UPWARD-LED CARRIER TRAY
# =============================================================================

def build_switch_tray(variant: str) -> Manifold:
    """
    Flat-printing drop-in electronics carrier disc (ZERO supports!).
    Holds:
      - Dead-center 8x8mm self-locking push button switch (8.3x8.3mm pocket)
      - Two upward-facing 5mm LED sockets at x = +/- up_led_x (use 1 or both!)
      - Two generous wire-routing slots at y = +/- 9.5mm
      - Anti-rotation notch on -Y edge matching Cap Body key tab
    """
    v = get_variant_spec(variant)
    r_tray = (v["head_id"] - 0.45) / 2.0  # 0.225mm radial clearance for smooth drop-in
    tray_t = 1.6
    pocket_wall_h = 6.2  # Cradles the 8x8x8.5mm switch body securely without hitting dome

    # Base disc
    tray = cyl(tray_t, r_tray, r_tray, 0.0)

    # Dead-center 8x8mm switch cradle walls (outer 10.7x10.7mm, inner 8.35x8.35mm)
    sw_outer = box(10.8, 10.8, pocket_wall_h, center_xy=True, z0=0.0)
    sw_inner = box(8.35, 8.35, pocket_wall_h + 1.0, center_xy=True, z0=0.8)  # 0.8mm floor seat
    # Pin clearance hole in center of switch floor (6.2x6.2mm so pins drop cleanly underneath)
    sw_pin_hole = box(6.2, 6.2, 2.0, center_xy=True, z0=-0.2)
    tray = (tray + sw_outer) - sw_inner - sw_pin_hole

    # Small side wire notches on switch pocket walls (along X) for neat lead exit
    for sy in (-1, 1):
        pass  # Pins exit downward through sw_pin_hole -> super clean!

    # Two upward-facing 5mm LED collars (at x = +/- up_led_x, y = 0)
    # 5mm LEDs insert from underneath: Ø5.30mm bore + Ø6.2mm underside flange counterbore
    for sx in (-v["up_led_x"], v["up_led_x"]):
        collar = cyl(3.2, 3.8, 3.6, 0.0, 48).translate([sx, 0.0, 0.0])
        bore = cyl(4.2, 5.30 / 2.0, 5.30 / 2.0, -0.2, 48).translate([sx, 0.0, 0.0])
        flange = cyl(1.1, 6.25 / 2.0, 6.25 / 2.0, -0.1, 48).translate([sx, 0.0, 0.0])
        tray = (tray + collar) - bore - flange

    # Two wire-routing slots at y = +/- 10.0mm (keeps wires tidy & away from threads)
    slot_y = r_tray - 5.2
    for sy in (-slot_y, slot_y):
        wslot = box(7.0, 3.6, 3.0, center_xy=True, z0=-0.5).translate([0.0, sy, 0.0])
        tray = tray - wslot

    # Anti-rotation alignment notch on -Y rim (matches 2.4mm key tab in Cap Body)
    notch = box(3.0, 2.6, 3.0, center_xy=True, z0=-0.5).translate([0.0, -r_tray + 0.5, 0.0])
    tray = tray - notch

    return tray


# =============================================================================
# PART 3: TRANSLUCENT DIFFUSER DOME LID (Screw-on top with captive button bore)
# =============================================================================

def build_diffuser_lid(variant: str) -> Manifold:
    """
    Prints UPSIDE-DOWN (flat/chamfered outer crown on build plate, threaded skirt UP)
    -> ZERO supports, glossy smooth top surface, crisp 45 deg male threads!
    Print in translucent/clear/white PETG or PLA for full glowing halo effect.
    """
    v = get_variant_spec(variant)
    r_head_out = v["head_od"] / 2.0

    # Male thread dimensions (with LID_THREAD_CLEARANCE subtracted from female thread)
    r_m_major = (v["lid_thread_major"] - LID_THREAD_CLEARANCE) / 2.0
    r_m_minor = (v["lid_thread_minor"] - LID_THREAD_CLEARANCE) / 2.0
    r_skirt_in = r_m_minor - 1.6  # 1.6mm solid skirt wall; inner dia ~29.8mm (USBC) / 27.1mm (CR2032)

    # Vertical dimensions (in upside-down print coordinates: Z = 0 is the TOP of the assembled cap!)
    # Assembled dome rises 5.4mm above Cap Body rim, giving 4.8mm optical diffusion gap above upward LEDs
    # and exact tactile alignment with the 8x8mm self-locking switch stem.
    dome_h = 5.4
    skirt_len = v["lid_thread_h"] - 0.3
    total_h = dome_h + skirt_len

    # 1) Outer frosted crown (smooth multi-step bevelled dome profile, <= 45 deg overhangs!)
    # Z = 0 is top crown flat face (print bed contact!)
    crown = (
        cyl(1.4, r_head_out - 2.8, r_head_out - 1.2, 0.0)
        + cyl(1.3, r_head_out - 1.2, r_head_out, 1.4)
        + cyl(dome_h - 2.7 + 0.05, r_head_out, r_head_out, 2.7)
    )
    # Add subtle grip flutes around the vertical rim band (Z = 2.7 to dome_h)
    crown = add_knurl_ribs(crown, r_head_out, 2.7, dome_h, count=36, rib_depth=0.35, rib_w=0.9)

    # 2) Threaded cylindrical skirt extending upward in print orientation (downward when assembled)
    skirt = (
        cyl(skirt_len - 0.6, r_m_minor, r_m_minor, dome_h - 0.05)
        + cyl(0.6, r_m_minor, r_m_minor - 0.5, total_h - 0.6)
    )
    lid = crown + skirt

    # 3) External 3-start coarse thread on the skirt
    lt_turns = (skirt_len - 1.4) / v["lid_thread_lead"]
    lid_threads_out = helical_thread_solid(
        r_base=r_m_minor - 0.40,
        r_tip=r_m_major,
        lead=v["lid_thread_lead"],
        starts=v["lid_thread_starts"],
        turns=max(0.48, lt_turns),
        z_start=dome_h + 0.5,
        h_base=1.95,
        h_crest=0.42,
        internal=False,
    )
    lt_clip = cyl(skirt_len - 0.7, r_m_major + 0.5, r_m_major + 0.5, dome_h + 0.2)
    lid = lid + (lid_threads_out ^ lt_clip)

    # 4) Hollow interior diffuser chamber (1.6mm top ceiling thickness for bright, even light diffusion!)
    wall_t = 1.6
    r_cavity_top = r_head_out - 3.8
    inner_cav = (
        cyl(1.5, r_cavity_top, r_skirt_in, wall_t)
        + cyl(total_h - wall_t - 1.4 + 0.5, r_skirt_in, r_skirt_in, wall_t + 1.45)
    )
    lid = lid - inner_cav

    # 5) Center Captive Push-Button Collar
    # Button plunger OD = 11.4mm; bore = 12.1mm (0.35mm radial play -> smooth click, zero binding!)
    # Retaining sleeve depth = 2.2mm from Z = 0 so button flange is captured cleanly behind collar.
    btn_sleeve = cyl(2.2, 15.4 / 2.0, 14.4 / 2.0, 0.0, 64)
    lid = lid + btn_sleeve

    # Through bore for button cap (Ø12.1mm) + recessed top chamfer for sleek look
    btn_bore = cyl(5.0, 12.1 / 2.0, 12.1 / 2.0, -0.5, 64)
    btn_top_chamfer = cyl(0.6, 12.9 / 2.0, 12.1 / 2.0, -0.05, 64)
    lid = lid - btn_bore - btn_top_chamfer

    return lid


# =============================================================================
# PART 4: CAPTIVE TACTILE BUTTON CAP (Press-fits onto 8x8mm switch stem)
# =============================================================================

def build_button_cap() -> Manifold:
    """
    Captive tactile push-button plunger cap (identical for both variants!).
    Prints flat-top-down (Z = 0 is top finger surface) -> ZERO supports!
    Exact stroke match for 8x8mm self-locking switch:
      - OFF (unpressed): +1.2mm proud above lid top
      - ON (latched):    +0.2mm sleek nearly-flush profile
      - Ø13.8mm captive flange prevents button from falling out of lid
      - 3.48 x 3.48mm square socket (2.7mm deep) press-fits onto 3.3mm switch stem
    """
    r_btn = 11.4 / 2.0
    r_flange = 13.8 / 2.0

    btn = (
        cyl(0.5, r_btn - 0.5, r_btn, 0.0, 64)
        + cyl(2.1, r_btn, r_btn, 0.5, 64)
        # 45 deg transition out to captive flange (Z = 2.6 to 3.4 -> flange top at Z = 3.4)
        + cyl(0.8, r_btn, r_flange, 2.6, 64)
        + cyl(0.7, r_flange, r_flange, 3.4, 64)
    )

    # Precision 3.48 x 3.48mm square socket for 3.3mm switch stem (Z = 1.4 to 4.1 -> 2.7mm engagement!)
    stem_socket = box(3.48, 3.48, 3.0, center_xy=True, z0=1.4)
    # Slight entry flare at Z = 3.7..4.2 for effortless press-fit onto switch stem
    stem_entry = box(3.95, 3.95, 0.5, center_xy=True, z0=3.7)
    btn = btn - stem_socket - stem_entry

    return btn


# =============================================================================
# BONUS: 10-MINUTE 3-THREAD FIT TEST RING PACK
# =============================================================================

def build_thread_test_ring(thread_key: str) -> Manifold:
    """
    Lightweight 9.5mm-tall open-top test ring to verify exact fit on your bottle
    in ~3 minutes (<1.5g filament) before printing the full cap!
    Identifiable by rim notches:
      1 notch  = PolandSpring_26_7mm (3-start)
      2 notches = PCO1881_28mm (1-start)
      3 notches = StillWater_29_25 (3-start)
    """
    t = BOTTLE_THREADS[thread_key]
    h = 9.5
    r_out = t["skirt_od"] / 2.0
    r_bt_major = (t["neck_major"] + FDM_THREAD_CLEARANCE) / 2.0
    r_bt_minor = (t["neck_minor"] + FDM_THREAD_CLEARANCE) / 2.0
    r_bt_bore = r_bt_major + 0.15

    # Outer ring with wide flat base + crisp 0.25mm entry lead-in
    m = cyl(h, r_out, r_out, 0.0) - cyl(h + 0.4, r_bt_bore, r_bt_bore, -0.2)
    m = m - cyl(0.55, r_bt_bore + 0.25, r_bt_bore, -0.05)

    # Internal bottle threads
    turns = min(t["turns"], (h - 2.0) / t["lead"])
    threads = helical_thread_solid(
        r_base=r_bt_bore + 0.45,
        r_tip=r_bt_minor,
        lead=t["lead"],
        starts=t["starts"],
        turns=turns,
        z_start=1.2,
        h_base=t["h_base"],
        h_crest=t["h_crest"],
        internal=True,
    )
    m = m + (threads ^ cyl(h - 0.6, r_out - 0.3, r_out - 0.3, 0.4))

    # Identification notches on the top rim (1 = PS 26.7, 2 = PCO 1881, 3 = 29/25)
    n_notches = t["test_notches"]
    for i in range(n_notches):
        ang = math.radians(-15.0 * (n_notches - 1) / 2.0 + i * 15.0)
        nx = r_out * math.cos(ang)
        ny = r_out * math.sin(ang)
        notch = cyl(2.2, 1.3, 1.3, h - 1.8, 16).translate([nx, ny, 0.0])
        m = m - notch

    return m


# =============================================================================
# BAMBU STUDIO MULTI-OBJECT 3MF EXPORTER (Standard 3MF Core Spec)
# =============================================================================

def export_bambu_3mf(parts: list, output_path: str):
    """
    Writes a clean, spec-compliant multi-object .3mf file that opens directly
    in Bambu Studio with all parts cleanly laid out flat on the build plate.
    `parts`: list of (name, trimesh.Trimesh, (tx, ty, tz))
    """
    ns = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    ET.register_namespace("", ns)

    model = ET.Element(f"{{{ns}}}model", unit="millimeter", attrib={"xml:lang": "en-US"})
    meta = ET.SubElement(model, f"{{{ns}}}metadata", name="Application")
    meta.text = "Lightening in a Bottle Cap Parametric CAD Generator"

    resources = ET.SubElement(model, f"{{{ns}}}resources")
    build = ET.SubElement(model, f"{{{ns}}}build")

    for idx, (name, tm, (tx, ty, tz)) in enumerate(parts, start=1):
        obj = ET.SubElement(resources, f"{{{ns}}}object", id=str(idx), type="model", name=name)
        mesh_el = ET.SubElement(obj, f"{{{ns}}}mesh")
        verts_el = ET.SubElement(mesh_el, f"{{{ns}}}vertices")
        for v in tm.vertices:
            ET.SubElement(
                verts_el,
                f"{{{ns}}}vertex",
                x=f"{v[0]:.4f}",
                y=f"{v[1]:.4f}",
                z=f"{v[2]:.4f}",
            )
        tris_el = ET.SubElement(mesh_el, f"{{{ns}}}triangles")
        for f in tm.faces:
            ET.SubElement(
                tris_el,
                f"{{{ns}}}triangle",
                v1=str(int(f[0])),
                v2=str(int(f[1])),
                v3=str(int(f[2])),
            )

        # Place on build plate with identity rotation and (tx, ty, tz) translation
        # 3MF transform is 3x4 row-major: m00 m01 m02 m10 m11 m12 m20 m21 m22 tx ty tz
        transform = f"1 0 0 0 1 0 0 0 1 {tx:.3f} {ty:.3f} {tz:.3f}"
        ET.SubElement(build, f"{{{ns}}}item", objectid=str(idx), transform=transform)

    model_xml = ET.tostring(model, encoding="utf-8", xml_declaration=True)

    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml" />\n'
        '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml" />\n'
        '</Types>\n'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2015/02/3dmodel" />\n'
        '</Relationships>\n'
    )

    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("3D/3dmodel.model", model_xml)


# =============================================================================
# MAIN BUILD PIPELINE & WATERPROOF MESH VALIDATION
# =============================================================================

def validate_and_export_stl(m: Manifold, path: str, label: str) -> trimesh.Trimesh:
    tm = to_trimesh(m)
    # Shift bottom cleanly to Z = 0
    z_min = float(tm.bounds[0][2])
    if abs(z_min) > 1e-6:
        tm.apply_translation([0.0, 0.0, -z_min])

    dims = tm.bounds[1] - tm.bounds[0]
    wt = tm.is_watertight
    vol = tm.volume
    assert wt, f"Mesh NOT watertight: {label}"
    assert vol > 0, f"Mesh volume <= 0: {label} ({vol})"

    tm.export(path)
    print(f"  [OK] {label:48s} | {dims[0]:5.1f} x {dims[1]:5.1f} x {dims[2]:5.1f} mm | vol={vol/1000:5.2f} cm3 | tris={len(tm.faces):6d} | watertight={wt}")
    return tm


def main():
    out_root = "/home/antigravity/led_bottle_cap"
    stl_dir = os.path.join(out_root, "stl")
    plate_dir = os.path.join(out_root, "bambu_3mf_plates")
    os.makedirs(stl_dir, exist_ok=True)
    os.makedirs(plate_dir, exist_ok=True)

    print("=== Generating LED Bottle Cap 3D Models ===\n")

    # Shared button cap
    btn_m = build_button_cap()
    btn_tm = validate_and_export_stl(btn_m, os.path.join(stl_dir, "Shared_04_Button_Cap.stl"), "Shared_04_Button_Cap")

    # Shared trays & diffuser lids per variant
    shared = {}
    for variant in ("USBC_LiPo", "CR2032_Slim"):
        print(f"\n--- Variant: {variant} ---")
        tray_m = build_switch_tray(variant)
        lid_m = build_diffuser_lid(variant)

        tray_tm = validate_and_export_stl(tray_m, os.path.join(stl_dir, f"{variant}_02_Switch_LED_Tray.stl"), f"{variant}_02_Switch_LED_Tray")
        lid_tm = validate_and_export_stl(lid_m, os.path.join(stl_dir, f"{variant}_03_Diffuser_Lid.stl"), f"{variant}_03_Diffuser_Lid")
        shared[variant] = (tray_tm, lid_tm)

        for tkey in BOTTLE_THREADS:
            body_m = build_cap_body(tkey, variant)
            body_name = f"{variant}_01_Cap_Body_{tkey}"
            body_tm = validate_and_export_stl(body_m, os.path.join(stl_dir, f"{body_name}.stl"), body_name)

            # Export complete ready-to-print Bambu Studio 3MF plate (all 4 parts nicely spaced)
            plate_parts = [
                (f"01_Cap_Body_{tkey}", body_tm, (0.0, 0.0, 0.0)),
                ("02_Switch_LED_Tray", tray_tm, (46.0, 0.0, 0.0)),
                ("03_Diffuser_Lid_Translucent", lid_tm, (0.0, 46.0, 0.0)),
                ("04_Button_Cap", btn_tm, (46.0, 46.0, 0.0)),
            ]
            plate_path = os.path.join(plate_dir, f"LED_Bottle_Cap_{variant}_{tkey}.3mf")
            export_bambu_3mf(plate_parts, plate_path)

    # Build 10-minute Thread Fit Test Ring Pack
    print("\n--- Thread Fit Test Rings ---")
    test_parts = []
    for idx, tkey in enumerate(BOTTLE_THREADS):
        rm = build_thread_test_ring(tkey)
        rtm = validate_and_export_stl(rm, os.path.join(stl_dir, f"TestRing_{idx+1}notch_{tkey}.stl"), f"TestRing_{idx+1}notch_{tkey}")
        test_parts.append((f"TestRing_{idx+1}notch_{tkey}", rtm, (idx * 40.0, 0.0, 0.0)))

    export_bambu_3mf(test_parts, os.path.join(plate_dir, "Thread_Test_Rings_All3.3mf"))
    print("\nAll STL and Bambu Studio 3MF files generated and verified watertight!")


if __name__ == "__main__":
    main()
