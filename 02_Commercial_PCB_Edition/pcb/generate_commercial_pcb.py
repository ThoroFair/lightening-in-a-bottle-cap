#!/usr/bin/python3
"""
Lightening in a Bottle Cap — Commercial PCB Edition (KiCad 7 + DRC + JLCPCB)
=============================================================================
Uses native KiCad 7 (pcbnew + kicad-cli) and official KiCad 7 footprints to
build a DRC-verified (0 errors, 0 unconnected nets) Ø31.2 mm circular 2-layer
PCB for the Lightening in a Bottle Cap (Commercial Screw-Locked Edition):

  - USB-C 16-pin receptacle (HRO TYPE-C-31-M-12, LCSC C165948) w/ 4 THT shield legs
  - 2x 5.1k ohm CC1/CC2 pulldown resistors (works on ALL USB-C PD chargers)
  - TP4054 (SOT-23-5, LCSC C668215) 1S LiPo charger set to safe 100 mA (10k Rprog)
  - Red 0603 charge-status LED (softly visible through translucent lid while charging)
  - Dead-center 8x8mm 6-pin DPDT latching switch (parallel poles for reliability)
  - Dual-Glow LEDs:
      * D1, D2: 2x top-side 0805 high-brightness SMD LEDs (translucent dome glow)
      * D3_TH + D3_SMD: dual-footprint downward bottle-lantern LED centered over the
        floor optical bore at (0, +6.5mm KiCad / 0, -6.5mm CAD)
  - 3 perimeter alignment notches keyed around the 3 M2 screw bosses
"""

import os
import re
import csv
import json
import math
import zipfile
import subprocess
import pcbnew

OUT_DIR = "/home/antigravity/led_bottle_cap/commercial_pcb_edition/pcb"
GERBER_DIR = os.path.join(OUT_DIR, "gerbers")
FP_ROOT = "/usr/share/kicad/footprints"

# Board center in KiCad canvas (mm) — +X right, +Y down (y_kicad = -y_cad)
CX, CY = 100.0, 100.0
BOARD_R = 15.6  # Ø31.2 mm circular PCB

# 3 Screw-boss key notches matching generate_commercial_caps.py EXACTLY
NOTCH_CENTERS_KICAD = [
    (16.5 * math.cos(math.radians(-30.0)),  16.5 * math.sin(math.radians(-30.0))),
    (16.5 * math.cos(math.radians(-150.0)), 16.5 * math.sin(math.radians(-150.0))),
    (16.5 * math.cos(math.radians(90.0)),   16.5 * math.sin(math.radians(90.0))),
]
NOTCH_R = 2.75


def pt(dx: float, dy: float) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I(pcbnew.FromMM(CX + dx), pcbnew.FromMM(CY + dy))


def rel_pt(px: float, py: float) -> pcbnew.VECTOR2I:
    return pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py))


def add_edge_line(board, p1, p2):
    seg = pcbnew.PCB_SHAPE(board)
    seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
    seg.SetLayer(pcbnew.Edge_Cuts)
    seg.SetWidth(pcbnew.FromMM(0.15))
    seg.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(p1[0]), pcbnew.FromMM(p1[1])))
    seg.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(p2[0]), pcbnew.FromMM(p2[1])))
    board.Add(seg)


def build_notched_circle_outline(board):
    n_pts = 360
    pts = []
    for i in range(n_pts):
        ang = 2.0 * math.pi * i / n_pts
        x = BOARD_R * math.cos(ang)
        y = BOARD_R * math.sin(ang)

        for (nx, ny) in NOTCH_CENTERS_KICAD:
            if math.hypot(x - nx, y - ny) < NOTCH_R:
                ux, uy = math.cos(ang), math.sin(ang)
                un = ux * nx + uy * ny
                c = (nx * nx + ny * ny) - NOTCH_R * NOTCH_R
                disc = un * un - c
                if disc >= 0:
                    t = un - math.sqrt(disc)
                    x, y = t * ux, t * uy
                break
        pts.append((CX + x, CY + y))

    for i in range(len(pts)):
        add_edge_line(board, pts[i], pts[(i + 1) % len(pts)])
    return pts


def load_fp(board, lib_dir: str, fp_name: str, ref: str, val: str, dx: float, dy: float, rot_deg: float = 0.0, bottom: bool = False):
    fp = pcbnew.FootprintLoad(os.path.join(FP_ROOT, lib_dir), fp_name)
    assert fp is not None, f"Failed to load footprint {lib_dir}/{fp_name}"
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.SetPosition(pt(dx, dy))
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.8), pcbnew.FromMM(0.8)))
    fp.Reference().SetTextThickness(pcbnew.FromMM(0.15))
    fp.Value().SetVisible(False)
    board.Add(fp)
    if bottom:
        fp.Flip(fp.GetPosition(), False)
    if rot_deg != 0.0:
        fp.SetOrientationDegrees(rot_deg)
    return fp


def make_switch_8x8_fp(board, ref: str, dx: float, dy: float):
    """Standard 8x8mm 6-pin DPDT Self-Locking Push Button Switch (2x3 DIP, 4.5x2.5mm pitch)."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetValue("SW_8x8_Latching")
    fp.SetFPID(pcbnew.LIB_ID("", "SW_Push_8x8mm_6Pin_DPDT"))
    fp.SetPosition(pt(dx, dy))
    board.Add(fp)

    pin_coords = [
        ("1", -2.5, -2.25), ("2", 0.0, -2.25), ("3", +2.5, -2.25),
        ("4", -2.5, +2.25), ("5", 0.0, +2.25), ("6", +2.5, +2.25),
    ]
    for pnum, px, py in pin_coords:
        pad = pcbnew.PAD(fp)
        pad.SetNumber(pnum)
        pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        pad.SetShape(pcbnew.PAD_SHAPE_RECT if pnum == "1" else pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetPos0(rel_pt(px, py))
        pad.SetPosition(pt(dx + px, dy + py))
        pad.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.60), pcbnew.FromMM(1.60)))
        pad.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.95), pcbnew.FromMM(0.95)))
        pad.SetLayerSet(pcbnew.LSET.AllCuMask())
        fp.Add(pad)

    # Silkscreen 8x8mm outline
    corners = [(-4.1, -4.1), (4.1, -4.1), (4.1, 4.1), (-4.1, 4.1)]
    for i in range(4):
        c1, c2 = corners[i], corners[(i + 1) % 4]
        s = pcbnew.FP_SHAPE(fp)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.F_SilkS)
        s.SetWidth(pcbnew.FromMM(0.15))
        s.SetStart(pt(dx + c1[0], dy + c1[1]))
        s.SetEnd(pt(dx + c2[0], dy + c2[1]))
        fp.Add(s)

    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    return fp


def make_battery_header_fp(board, ref: str, dx: float, dy: float):
    """2-pin 2.0mm pitch LiPo Battery Pads (B+ square pin 1, B- round pin 2)."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetValue("LiPo_B+_B-")
    fp.SetFPID(pcbnew.LIB_ID("", "Conn_Battery_2Pin_P2.0mm"))
    fp.SetPosition(pt(dx, dy))
    board.Add(fp)

    for pnum, px, shape in [("1", -1.0, pcbnew.PAD_SHAPE_RECT), ("2", +1.0, pcbnew.PAD_SHAPE_CIRCLE)]:
        pad = pcbnew.PAD(fp)
        pad.SetNumber(pnum)
        pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        pad.SetShape(shape)
        pad.SetPos0(rel_pt(px, 0.0))
        pad.SetPosition(pt(dx + px, dy))
        pad.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.45), pcbnew.FromMM(1.45)))
        pad.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.85), pcbnew.FromMM(0.85)))
        pad.SetLayerSet(pcbnew.LSET.AllCuMask())
        fp.Add(pad)

    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    return fp


def add_silk_text(board, text: str, dx: float, dy: float, size_mm: float = 0.85, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetLayer(layer)
    t.SetPosition(pt(dx, dy))
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size_mm), pcbnew.FromMM(size_mm)))
    t.SetTextThickness(pcbnew.FromMM(0.15))
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


def get_pad_pos(fp, pad_num: str):
    for p in fp.Pads():
        if p.GetNumber() == pad_num:
            pos = p.GetPosition()
            return (pcbnew.ToMM(pos.x) - CX, pcbnew.ToMM(pos.y) - CY)
    raise ValueError(f"Pad {pad_num} not found in {fp.GetReference()}")


def get_all_pad_positions(fp, pad_num: str):
    out = []
    for p in fp.Pads():
        if p.GetNumber() == pad_num:
            pos = p.GetPosition()
            out.append((pcbnew.ToMM(pos.x) - CX, pcbnew.ToMM(pos.y) - CY))
    return out


def set_pad_net(fp, pad_nums, net):
    if isinstance(pad_nums, str):
        pad_nums = [pad_nums]
    for p in fp.Pads():
        if p.GetNumber() in pad_nums:
            p.SetNet(net)


def add_track(board, net, pts_rel, width_mm: float = 0.30, layer=pcbnew.F_Cu):
    for i in range(len(pts_rel) - 1):
        p0, p1 = pts_rel[i], pts_rel[i + 1]
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 1e-4:
            continue
        tr = pcbnew.PCB_TRACK(board)
        tr.SetStart(pt(p0[0], p0[1]))
        tr.SetEnd(pt(p1[0], p1[1]))
        tr.SetWidth(pcbnew.FromMM(width_mm))
        tr.SetLayer(layer)
        tr.SetNet(net)
        board.Add(tr)


def add_via(board, net, dx: float, dy: float, dia_mm: float = 0.60, drill_mm: float = 0.30):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pt(dx, dy))
    v.SetWidth(pcbnew.FromMM(dia_mm))
    v.SetDrill(pcbnew.FromMM(drill_mm))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(net)
    board.Add(v)


def add_ground_zone(board, gnd_net, outline_pts):
    zone = pcbnew.ZONE(board)
    zone.SetLayer(pcbnew.B_Cu)
    zone.SetNet(gnd_net)
    zone.SetLocalClearance(pcbnew.FromMM(0.25))
    zone.SetMinThickness(pcbnew.FromMM(0.20))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    zone.SetThermalReliefGap(pcbnew.FromMM(0.25))
    zone.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.30))

    poly = zone.Outline()
    poly.NewOutline()
    for (x, y) in outline_pts[::3]:
        rx, ry = x - CX, y - CY
        r = math.hypot(rx, ry)
        scale = (r - 0.55) / r
        px, py = rx * scale, ry * scale
        # Keep B.Cu pour cleanly below J1's NPTH alignment pegs (at y=-9.4) -> stop at y=-8.2
        if py < -8.2:
            py = -8.2
        poly.Append(pcbnew.FromMM(CX + px), pcbnew.FromMM(CY + py))
    board.Add(zone)
    return zone


def build_board():
    os.makedirs(GERBER_DIR, exist_ok=True)
    pcb_path = os.path.join(OUT_DIR, "LED_BottleCap_Commercial.kicad_pcb")
    board = pcbnew.NewBoard(pcb_path)

    # JLCPCB 2-layer standard manufacturing rules (generous margins)
    ds = board.GetDesignSettings()
    ds.m_TrackMinWidth = pcbnew.FromMM(0.15)
    ds.m_ViasMinSize = pcbnew.FromMM(0.50)
    ds.m_ViasMinDrill = pcbnew.FromMM(0.30)
    ds.m_MinClearance = pcbnew.FromMM(0.15)
    ds.m_CopperEdgeClearance = pcbnew.FromMM(0.40)
    ds.m_HoleToHoleMin = pcbnew.FromMM(0.35)
    ds.m_SolderMaskExpansion = pcbnew.FromMM(0.05)

    net_names = [
        "GND", "VBUS", "CC1", "CC2", "CHRG_N", "CHRG_LED",
        "PROG", "VBAT", "SW_OUT", "LED1_A", "LED2_A", "LED3_A",
    ]
    nets = {}
    for idx, name in enumerate(net_names, start=1):
        ni = pcbnew.NETINFO_ITEM(board, name, idx)
        board.Add(ni)
        nets[name] = ni

    # 1) Circular PCB outline with 3 screw-boss notches
    outline_pts = build_notched_circle_outline(board)

    # 2) Place all footprints with generous courtyard spacing (zero overlaps!)
    j1 = load_fp(board, "Connector_USB.pretty", "USB_C_Receptacle_HRO_TYPE-C-31-M-12", "J1", "USB-C_16P", 0.0, -12.0, rot_deg=180.0)
    sw1 = make_switch_8x8_fp(board, "SW1", 0.0, 0.0)
    j2 = make_battery_header_fp(board, "J2", +8.8, -4.8)

    # USB-C CC pulldown resistors (5.1k 0603) directly below J1 B5/A5
    r1 = load_fp(board, "Resistor_SMD.pretty", "R_0603_1608Metric", "R1", "5.1k", -2.5, -5.6, rot_deg=180.0)
    r2 = load_fp(board, "Resistor_SMD.pretty", "R_0603_1608Metric", "R2", "5.1k", +2.5, -5.6, rot_deg=0.0)

    # West-side TP4054 Charger Block (generous spacing, >=1.7mm inside board & screw-boss notch!)
    u1 = load_fp(board, "Package_TO_SOT_SMD.pretty", "SOT-23-5", "U1", "TP4054", -8.2, -2.4, rot_deg=0.0)
    c1 = load_fp(board, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C1", "10uF", -7.0, -8.2, rot_deg=90.0)
    d_chg = load_fp(board, "LED_SMD.pretty", "LED_0603_1608Metric", "D_CHG", "RED_CHG", -9.7, -6.2, rot_deg=0.0)
    # R4 sits cleanly above U1.2 GND (-2.4) and well clear of both D_CHG and the 150-deg notch
    r4 = load_fp(board, "Resistor_SMD.pretty", "R_0603_1608Metric", "R4", "1k", -11.8, -3.8, rot_deg=90.0)
    r3 = load_fp(board, "Resistor_SMD.pretty", "R_0603_1608Metric", "R3", "10k", -4.9, -3.6, rot_deg=90.0)
    c2 = load_fp(board, "Capacitor_SMD.pretty", "C_0805_2012Metric", "C2", "10uF", -8.2, +1.0, rot_deg=0.0)

    # Upward Dome Glow LEDs (D1 left, D2 right) + Current Limiters (R5, R6)
    d1 = load_fp(board, "LED_SMD.pretty", "LED_0805_2012Metric", "D1", "LED_UP_L", -9.6, +4.6, rot_deg=0.0)
    r5 = load_fp(board, "Resistor_SMD.pretty", "R_0603_1608Metric", "R5", "100R", -6.0, +5.8, rot_deg=180.0)

    d2 = load_fp(board, "LED_SMD.pretty", "LED_0805_2012Metric", "D2", "LED_UP_R", +9.6, +4.6, rot_deg=180.0)
    r6 = load_fp(board, "Resistor_SMD.pretty", "R_0603_1608Metric", "R6", "100R", +6.0, +5.8, rot_deg=0.0)

    # Downward Bottle-Lantern LED (Dual Footprint over floor optical bore at (0, +6.5))
    d3_th = load_fp(board, "LED_THT.pretty", "LED_D5.0mm", "D3_TH", "LED_5MM_DOWN", -1.27, +6.5, rot_deg=0.0)
    d3_smd = load_fp(board, "LED_SMD.pretty", "LED_0805_2012Metric", "D3_SMD", "LED_DOWN_BOT", 0.0, +9.0, rot_deg=0.0, bottom=True)
    r7 = load_fp(board, "Resistor_SMD.pretty", "R_0603_1608Metric", "R7", "100R", +5.2, +8.6, rot_deg=180.0)

    for fp in [j1, r1, r2, u1, c1, r3, r4, d_chg, c2, d1, r5, d2, r6, d3_th, d3_smd, r7]:
        fp.Reference().SetVisible(False)

    add_silk_text(board, "B+", +7.8, -3.2, 0.85)
    add_silk_text(board, "B-", +9.8, -3.2, 0.85)
    add_silk_text(board, "LIGHTENING", 0.0, +11.6, 0.85)
    add_silk_text(board, "5V 100mA", 0.0, +12.9, 0.80)
    add_silk_text(board, "DOWN LED", 0.0, +11.4, 0.85, layer=pcbnew.B_SilkS)

    # 3) Assign Nets to Every Pad
    set_pad_net(j1, ["A1", "B12", "A12", "B1", "S1"], nets["GND"])
    set_pad_net(j1, ["A4", "B9", "A9", "B4"], nets["VBUS"])
    set_pad_net(j1, "A5", nets["CC1"])
    set_pad_net(j1, "B5", nets["CC2"])

    set_pad_net(r1, "1", nets["CC2"])
    set_pad_net(r1, "2", nets["GND"])
    set_pad_net(r2, "1", nets["CC1"])
    set_pad_net(r2, "2", nets["GND"])

    # U1 (TP4054: 1=CHRG, 2=GND, 3=BAT, 4=VCC, 5=PROG)
    set_pad_net(u1, "1", nets["CHRG_N"])
    set_pad_net(u1, "2", nets["GND"])
    set_pad_net(u1, "3", nets["VBAT"])
    set_pad_net(u1, "4", nets["VBUS"])
    set_pad_net(u1, "5", nets["PROG"])

    set_pad_net(c1, "1", nets["VBUS"])
    set_pad_net(c1, "2", nets["GND"])
    set_pad_net(r3, "1", nets["PROG"])
    set_pad_net(r3, "2", nets["GND"])
    set_pad_net(r4, "1", nets["CHRG_N"])
    set_pad_net(r4, "2", nets["CHRG_LED"])
    set_pad_net(d_chg, "1", nets["CHRG_LED"])
    set_pad_net(d_chg, "2", nets["VBUS"])
    set_pad_net(c2, "1", nets["VBAT"])
    set_pad_net(c2, "2", nets["GND"])

    set_pad_net(j2, "1", nets["VBAT"])
    set_pad_net(j2, "2", nets["GND"])

    set_pad_net(sw1, ["2", "5"], nets["VBAT"])
    set_pad_net(sw1, ["3", "6"], nets["SW_OUT"])

    set_pad_net(r5, "1", nets["SW_OUT"])
    set_pad_net(r5, "2", nets["LED1_A"])
    set_pad_net(d1, "2", nets["LED1_A"])
    set_pad_net(d1, "1", nets["GND"])

    set_pad_net(r6, "1", nets["SW_OUT"])
    set_pad_net(r6, "2", nets["LED2_A"])
    set_pad_net(d2, "2", nets["LED2_A"])
    set_pad_net(d2, "1", nets["GND"])

    set_pad_net(r7, "1", nets["SW_OUT"])
    set_pad_net(r7, "2", nets["LED3_A"])
    set_pad_net(d3_th, "2", nets["LED3_A"])
    set_pad_net(d3_th, "1", nets["GND"])
    set_pad_net(d3_smd, "2", nets["LED3_A"])
    set_pad_net(d3_smd, "1", nets["GND"])

    # 4) Route Clean, DRC-Verified Copper Tracks!
    p_j1_a1 = get_pad_pos(j1, "A1")
    p_j1_b1 = get_pad_pos(j1, "B1")
    p_j1_a4 = get_pad_pos(j1, "A4")
    p_j1_b4 = get_pad_pos(j1, "B4")
    p_j1_a5 = get_pad_pos(j1, "A5")
    p_j1_b5 = get_pad_pos(j1, "B5")
    s1_pads = get_all_pad_positions(j1, "S1")
    s1_left_rear = min([p for p in s1_pads if p[0] < 0], key=lambda p: abs(p[1] - (-8.87)))
    s1_right_rear = min([p for p in s1_pads if p[0] > 0], key=lambda p: abs(p[1] - (-8.87)))
    s1_left_front = min([p for p in s1_pads if p[0] < 0], key=lambda p: abs(p[1] - (-13.05)))
    s1_right_front = min([p for p in s1_pads if p[0] > 0], key=lambda p: abs(p[1] - (-13.05)))

    # Connect J1 GND outer pads A1/B1 HORIZONTALLY outward first -> into S1 rear shield legs (1.0mm clear of NPTH!)
    add_track(board, nets["GND"], [p_j1_b1, (s1_left_rear[0], p_j1_b1[1]), s1_left_rear], 0.30)
    add_track(board, nets["GND"], [p_j1_a1, (s1_right_rear[0], p_j1_a1[1]), s1_right_rear], 0.30)
    add_track(board, nets["GND"], [s1_left_front, s1_left_rear, (s1_left_rear[0], -7.8)], 0.40, layer=pcbnew.B_Cu)
    add_track(board, nets["GND"], [s1_right_front, s1_right_rear, (s1_right_rear[0], -7.8)], 0.40, layer=pcbnew.B_Cu)

    # CC2 & CC1 straight down from J1 B5/A5 into R1.1 / R2.1
    p_r1_1, p_r1_2 = get_pad_pos(r1, "1"), get_pad_pos(r1, "2")
    p_r2_1, p_r2_2 = get_pad_pos(r2, "1"), get_pad_pos(r2, "2")
    add_track(board, nets["CC2"], [p_j1_b5, (p_j1_b5[0], -6.5), (p_r1_1[0], -6.5), p_r1_1], 0.22)
    add_track(board, nets["CC1"], [p_j1_a5, (p_j1_a5[0], -6.5), (p_r2_1[0], -6.5), p_r2_1], 0.22)

    # VBUS: drop J1 A4 (+2.45) & B4 (-2.45) to vias at (±2.45, -6.85), bridge on B.Cu to C1.1 & straight down at x=-5.65 to U1.4!
    # Ensure vertical C1 has pad 1 (VBUS) on BOTTOM (-7.25) and pad 2 (GND) on TOP (-9.15)
    p_c1_1, p_c1_2 = get_pad_pos(c1, "1"), get_pad_pos(c1, "2")
    if p_c1_1[1] < p_c1_2[1]:
        c1.SetOrientationDegrees(270.0)
        p_c1_1, p_c1_2 = get_pad_pos(c1, "1"), get_pad_pos(c1, "2")
    p_dchg_1, p_dchg_2 = get_pad_pos(d_chg, "1"), get_pad_pos(d_chg, "2")
    p_u1_1 = get_pad_pos(u1, "1")  # (-9.34, -3.35) CHRG
    p_u1_2 = get_pad_pos(u1, "2")  # (-9.34, -2.40) GND
    p_u1_3 = get_pad_pos(u1, "3")  # (-9.34, -1.45) BAT
    p_u1_4 = get_pad_pos(u1, "4")  # (-7.06, -1.45) VCC
    p_u1_5 = get_pad_pos(u1, "5")  # (-7.06, -3.35) PROG

    add_track(board, nets["VBUS"], [p_j1_a4, (+2.45, -6.85)], 0.30)
    add_via(board, nets["VBUS"], +2.45, -6.85)
    add_track(board, nets["VBUS"], [p_j1_b4, (-2.45, -6.85)], 0.30)
    add_via(board, nets["VBUS"], -2.45, -6.85)
    # B.Cu VBUS bus: +2.45 -> -2.45 -> -5.65 (y = -6.85), then straight down x = -5.65 to y = -1.45!
    add_track(board, nets["VBUS"], [(+2.45, -6.85), (-2.45, -6.85), (-5.65, -6.85)], 0.35, layer=pcbnew.B_Cu)
    add_via(board, nets["VBUS"], -5.65, -6.85)
    add_track(board, nets["VBUS"], [(-5.65, -6.85), (p_c1_1[0], -6.85), p_c1_1], 0.35)

    # Low-inductance GND return from C1.2 (-7.0, -9.15) directly into J1 rear-left GND shield leg (-4.32, -8.87)
    add_track(board, nets["GND"], [p_c1_2, (s1_left_rear[0], p_c1_2[1]), s1_left_rear], 0.35)

    # VBUS from C1.1 (-7.0, -7.25) -> D_CHG Anode (pad 2 at -8.71, -5.8)
    add_track(board, nets["VBUS"], [p_c1_1, (p_dchg_2[0], p_c1_1[1]), p_dchg_2], 0.25)

    # VBUS straight down on B.Cu from (-5.65, -6.85) -> (-5.65, -1.45) -> via -> U1.4 VCC (clears SW1 by 2.3mm!)
    add_track(board, nets["VBUS"], [(-5.65, -6.85), (-5.65, -1.45)], 0.35, layer=pcbnew.B_Cu)
    add_via(board, nets["VBUS"], -5.65, -1.45)
    add_track(board, nets["VBUS"], [(-5.65, -1.45), p_u1_4], 0.30)

    # PROG: ensure R3 pad 1 (PROG) is BOTTOM (y=-2.775) and pad 2 (GND) is TOP (y=-4.425)!
    p_r3_1, p_r3_2 = get_pad_pos(r3, "1"), get_pad_pos(r3, "2")
    if p_r3_1[1] < p_r3_2[1]:
        r3.SetOrientationDegrees(270.0)
        p_r3_1, p_r3_2 = get_pad_pos(r3, "1"), get_pad_pos(r3, "2")
    add_track(board, nets["PROG"], [p_u1_5, (-6.2, p_u1_5[1]), (-6.2, p_r3_1[1]), p_r3_1], 0.22)

    # CHRG_N & CHRG_LED: ensure R4 pad 1 (CHRG_N) is BOTTOM (-3.275) and pad 2 (CHRG_LED) is TOP (-4.925)!
    p_r4_1, p_r4_2 = get_pad_pos(r4, "1"), get_pad_pos(r4, "2")
    if p_r4_1[1] < p_r4_2[1]:
        r4.SetOrientationDegrees(270.0)
        p_r4_1, p_r4_2 = get_pad_pos(r4, "1"), get_pad_pos(r4, "2")
    add_track(board, nets["CHRG_N"], [p_u1_1, (-10.3, p_u1_1[1]), (-10.3, p_r4_1[1]), p_r4_1], 0.22)
    add_track(board, nets["CHRG_LED"], [p_r4_2, (p_dchg_1[0], p_r4_2[1]), p_dchg_1], 0.22)

    # VBAT: U1.3 (-9.34, -1.45) -> C2.1 (-9.15, +1.0) -> SW1 pins 2 & 5 -> J2 pin 1 (B+)
    p_c2_1, p_c2_2 = get_pad_pos(c2, "1"), get_pad_pos(c2, "2")
    p_sw_2, p_sw_5 = get_pad_pos(sw1, "2"), get_pad_pos(sw1, "5")
    p_sw_3, p_sw_6 = get_pad_pos(sw1, "3"), get_pad_pos(sw1, "6")
    p_j2_1, p_j2_2 = get_pad_pos(j2, "1"), get_pad_pos(j2, "2")

    add_track(board, nets["VBAT"], [p_u1_3, (-9.34, p_c2_1[1]), p_c2_1], 0.35)
    add_track(board, nets["VBAT"], [p_c2_1, (-9.15, +2.4), (-4.6, +2.4), (-4.6, 0.0), (0.0, 0.0), p_sw_2], 0.35)
    add_track(board, nets["VBAT"], [(0.0, 0.0), p_sw_5], 0.35)
    add_track(board, nets["VBAT"], [p_sw_2, (0.0, -3.8), (p_j2_1[0], -3.8), p_j2_1], 0.35)

    # SW_OUT: SW1 pins 3 & 6 -> R5.1, R6.1, R7.1
    p_r5_1, p_r5_2 = get_pad_pos(r5, "1"), get_pad_pos(r5, "2")
    p_r6_1, p_r6_2 = get_pad_pos(r6, "1"), get_pad_pos(r6, "2")
    p_r7_1, p_r7_2 = get_pad_pos(r7, "1"), get_pad_pos(r7, "2")

    add_track(board, nets["SW_OUT"], [p_sw_3, p_sw_6], 0.35)
    add_track(board, nets["SW_OUT"], [p_sw_6, (+4.2, +2.25), (+4.2, p_r6_1[1]), p_r6_1], 0.30)
    add_track(board, nets["SW_OUT"], [p_r6_1, (+5.175, +7.2), (p_r7_1[0], +7.2), p_r7_1], 0.30)
    add_track(board, nets["SW_OUT"], [p_sw_6, (+2.5, +4.1), (-4.2, +4.1), (-4.2, p_r5_1[1]), p_r5_1], 0.30)

    # LED Anodes
    p_d1_1, p_d1_2 = get_pad_pos(d1, "1"), get_pad_pos(d1, "2")
    p_d2_1, p_d2_2 = get_pad_pos(d2, "1"), get_pad_pos(d2, "2")
    p_d3th_1, p_d3th_2 = get_pad_pos(d3_th, "1"), get_pad_pos(d3_th, "2")
    p_d3sm_1, p_d3sm_2 = get_pad_pos(d3_smd, "1"), get_pad_pos(d3_smd, "2")

    add_track(board, nets["LED1_A"], [p_r5_2, (p_d1_2[0], p_r5_2[1]), p_d1_2], 0.30)
    add_track(board, nets["LED2_A"], [p_r6_2, (p_d2_2[0], p_r6_2[1]), p_d2_2], 0.30)
    add_track(board, nets["LED3_A"], [p_r7_2, (+2.6, p_r7_2[1]), (+2.6, p_d3th_2[1]), p_d3th_2], 0.30)
    add_track(board, nets["LED3_A"], [p_d3th_2, (p_d3sm_2[0], p_d3th_2[1]), p_d3sm_2], 0.30, layer=pcbnew.B_Cu)

    # GND Vias (every single via placed cleanly >= 1.0mm from other nets & B.Cu tracks!)
    gnd_links = [
        (p_r1_2, (-4.3, -5.6)),                 # Clears B.Cu VBUS at x=-5.65 by 1.35mm!
        (p_r2_2, (+4.5, -5.6)),
        (p_r3_2, (p_r3_2[0] + 1.0, p_r3_2[1])), # Top pad of R3 (-4.9, -4.425) -> via (-3.9, -4.425)!
        (p_u1_2, (-10.8, -2.20)),               # Strictly below R4 (-3.275) by >1.0mm!
        (p_c2_2, (-6.2, +1.0)),
        (p_d1_1, (-11.6, +4.6)),
        (p_d2_1, (+11.6, +4.6)),
    ]
    for p_start, p_via in gnd_links:
        add_track(board, nets["GND"], [p_start, p_via], 0.30)
        add_via(board, nets["GND"], p_via[0], p_via[1])

    # 5) Pour Solid Bottom Ground Plane (B.Cu)
    add_ground_zone(board, nets["GND"], outline_pts)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    # 6) Save Native KiCad 7 PCB & Project Files
    board.Save(pcb_path)
    pro_path = os.path.join(OUT_DIR, "LED_BottleCap_Commercial.kicad_pro")
    with open(pro_path, "w", encoding="utf-8") as f:
        json.dump({"meta": {"filename": "LED_BottleCap_Commercial.kicad_pro", "version": 1}}, f, indent=2)
    print(f"Saved KiCad PCB -> {pcb_path}")

    # 7) Run Native KiCad 7 DRC!
    drc_path = os.path.join(OUT_DIR, "drc_report.txt")
    # Reload cleanly before DRC so zone fill & net connectivity match fresh KiCad state
    b_check = pcbnew.LoadBoard(pcb_path)
    pcbnew.WriteDRCReport(b_check, drc_path, pcbnew.EDA_UNITS_MILLIMETRES, True)
    with open(drc_path, "r", encoding="utf-8") as f:
        drc_txt = f.read()

    err_count = len(re.findall(r"Severity:\s*error", drc_txt))
    m_unconn = re.search(r"Found (\d+) unconnected pads", drc_txt)
    unconn_count = int(m_unconn.group(1)) if m_unconn else 0
    print(f"KiCad 7 DRC Result: errors={err_count}, unconnected_pads={unconn_count}")
    if err_count > 0 or unconn_count > 0:
        print(drc_txt)
        return err_count, unconn_count

    # 8) Export Production Gerbers + Excellon Drills via kicad-cli
    subprocess.run([
        "kicad-cli", "pcb", "export", "gerbers",
        "--output", GERBER_DIR,
        "--layers", "F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
        "--subtract-soldermask",
        pcb_path,
    ], check=True)

    subprocess.run([
        "kicad-cli", "pcb", "export", "drill",
        "--output", GERBER_DIR + "/",
        "--format", "excellon",
        "--drill-origin", "absolute",
        "--excellon-units", "mm",
        pcb_path,
    ], check=True)

    gerber_zip = os.path.join(OUT_DIR, "Gerber_LED_BottleCap_v1.zip")
    with zipfile.ZipFile(gerber_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fn in sorted(os.listdir(GERBER_DIR)):
            zf.write(os.path.join(GERBER_DIR, fn), fn)
    print(f"Exported JLCPCB Gerber ZIP -> {gerber_zip}")

    # 9) Export JLCPCB BOM & CPL CSVs
    bom_rows = [
        ("USB-C 16P Receptacle (HRO TYPE-C-31-M-12)", "J1", "USB_C_Receptacle_HRO_TYPE-C-31-M-12", "C165948", "JLCPCB Extended (167k+ stock)"),
        ("TP4054 1S LiPo Charger IC (SOT-23-5)", "U1", "SOT-23-5", "C668215", "JLCPCB Extended (UMW TP4054)"),
        ("5.1k 1% 0603 Resistor (USB-C CC1/CC2)", "R1,R2", "R_0603_1608Metric", "C23186", "JLCPCB Basic"),
        ("10k 1% 0603 Resistor (TP4054 Rprog = 100mA)", "R3", "R_0603_1608Metric", "C25804", "JLCPCB Basic (swap to C23186 5.1k for 196mA)"),
        ("1k 1% 0603 Resistor (Charge LED)", "R4", "R_0603_1608Metric", "C21190", "JLCPCB Basic"),
        ("100R 1% 0603 Resistor (LED Current Limit)", "R5,R6,R7", "R_0603_1608Metric", "C22775", "JLCPCB Basic (use 220R for Red/Amber LEDs)"),
        ("10uF 25V X5R 0805 MLCC Capacitor", "C1,C2", "C_0805_2012Metric", "C15850", "JLCPCB Basic"),
        ("Red 0603 Charge Indicator LED", "D_CHG", "LED_0603_1608Metric", "C2286", "JLCPCB Basic"),
        ("Emerald Green 0805 High-Bright LED (Upward)", "D1,D2", "LED_0805_2012Metric", "C2297", "JLCPCB Basic (swap LCSC # for Blue/White/Red)"),
        ("Optional Bottom-Side Downward 0805 LED", "D3_SMD", "LED_0805_2012Metric", "C2297", "Optional (DNP if using 5mm THT D3_TH)"),
        ("8x8mm 6-Pin DPDT Self-Locking Push Switch", "SW1", "SW_Push_8x8mm_6Pin_DPDT", "DNP_THT", "Hand-solder THT (10 sec) or JLCPCB THT"),
        ("5mm Colored/Auto-RGB Downward LED (THT)", "D3_TH", "LED_D5.0mm", "DNP_THT", "Hand-solder THT (optional if D3_SMD populated)"),
        ("2-Pin 2.0mm LiPo Battery Pads (B+ / B-)", "J2", "Conn_Battery_2Pin_P2.0mm", "DNP_THT", "Solder 3.7V LiPo (501220/601220) or JST-PH"),
    ]
    with open(os.path.join(OUT_DIR, "BOM_JLCPCB.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Notes"])
        w.writerows(bom_rows)

    smt_refs = {"J1", "U1", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "C1", "C2", "D_CHG", "D1", "D2", "D3_SMD"}
    with open(os.path.join(OUT_DIR, "CPL_JLCPCB.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for fp in sorted(b_check.GetFootprints(), key=lambda x: x.GetReference()):
            ref = fp.GetReference()
            if ref not in smt_refs:
                continue
            pos = fp.GetPosition()
            mx = pcbnew.ToMM(pos.x)
            my = -pcbnew.ToMM(pos.y)
            layer = "Bottom" if fp.GetLayer() == pcbnew.B_Cu else "Top"
            rot = fp.GetOrientationDegrees() % 360.0
            w.writerow([ref, f"{mx:.4f}mm", f"{my:.4f}mm", layer, f"{rot:.1f}"])

    # 10) Export high-res Top & Bottom SVGs via kicad-cli
    subprocess.run([
        "kicad-cli", "pcb", "export", "svg",
        "--output", os.path.join(OUT_DIR, "pcb_top.svg"),
        "--layers", "F.Cu,F.SilkS,F.Mask,Edge.Cuts",
        "--page-size-mode", "2",
        pcb_path,
    ], check=True)
    subprocess.run([
        "kicad-cli", "pcb", "export", "svg",
        "--output", os.path.join(OUT_DIR, "pcb_bottom.svg"),
        "--layers", "B.Cu,B.SilkS,B.Mask,Edge.Cuts",
        "--mirror",
        "--page-size-mode", "2",
        pcb_path,
    ], check=True)

    return 0, 0


if __name__ == "__main__":
    errs, unconn = build_board()
    if errs > 0 or unconn > 0:
        raise SystemExit(1)
    print("\nSUCCESS: Commercial PCB passed KiCad 7 DRC with 0 errors and 0 unconnected pads!")
