# Lightening in a Bottle Cap

> Custom 3D-printed LED water bottle cap engineered for **Bambu Lab A1** in PETG or colorFabb XT, turning everyday hydration into a glowing beacon. Features thread-locked **Clear FDA food-grade silicone barrier discs** (`Ø27–29.5 × 1.5 mm`) for **PCO 1881**, **Poland Spring**, and **Still Water 29/25** bottles, tuned with `0.16 mm` layers, `3` wall loops, and zero supports.

**Repository**: [`ThoroFair/lightening-in-a-bottle-cap`](https://github.com/ThoroFair/lightening-in-a-bottle-cap)

---

## Visual Overview

| Commercial PCB Edition (Exploded Assembly) | Custom Ø31.2 mm Circular PCB (DRC Verified) |
|---|---|
| ![Commercial 4-Part Exploded Assembly](02_Commercial_PCB_Edition/docs/commercial_cap_3d_preview.png) | ![Commercial Circular PCB Layout](02_Commercial_PCB_Edition/docs/commercial_pcb_layout_preview.png) |

![Commercial Engineering Cutaway Blueprint](02_Commercial_PCB_Edition/docs/commercial_pcb_cap_blueprint.png)

---

## Supported Bottle Thread Standards

- **28 mm PCO 1881** (1-start — Smartwater, Dasani, Aquafina, LifeWTR, soda bottles) — *#1 recommended universal fit*
- **26.7 mm US 3-Start** (PCF-26P / GME 30.23 — Poland Spring, Deer Park, Zephyrhills, Pure Life)
- **29/25 3-Start** (GME 30.26 — European & lightweight private-label still water bottles)

---

## Repository Structure

### Section 1 — [DIY Hand-Wired Edition](01_DIY_HandWired_Edition/LED_Bottle_Cap_Build_Guide.md) (`01_DIY_HandWired_Edition/`)
Best for **1–10 rapid prototypes** using off-the-shelf components with zero PCB lead time.
- **Two Power Variants**:
  - `USBC_LiPo` (`Ø38.0 × 39.7 mm` PCO 1881): Side USB-C charger (`TP4057`/`TP4054`), `502025` 3.7V LiPo with BMS, drop-in switch/LED tray, twist-on 3-start diffuser lid.
  - `CR2032_Slim` (`Ø35.0 × 34.8 mm` PCO 1881): Ultra-slim replaceable CR2032 coin-cell variant *(hobby/adult use only)*.
- **Includes**:
  - [`LED_Bottle_Cap_Build_Guide.md`](01_DIY_HandWired_Edition/LED_Bottle_Cap_Build_Guide.md) — BOM, Mermaid wiring diagrams, Bambu Studio settings, assembly guide
  - [`bambu_3mf_plates/`](01_DIY_HandWired_Edition/bambu_3mf_plates/) — 7 pre-plated `.3mf` files (including the 10-minute `Thread_Test_Rings_All3.3mf` fit-check pack)
  - [`stl/`](01_DIY_HandWired_Edition/stl/) — 14 single-body watertight STLs (45° printable buttress threads, wide 2.3–2.6 mm bed contact base, captive silicone disc seat)
  - [`scripts/`](01_DIY_HandWired_Edition/scripts/) — Parametric `manifold3d` Python generator & topological validator

### Section 2 — [Commercial PCB & Screw-Locked Edition](02_Commercial_PCB_Edition/COMMERCIAL_PRODUCTION_GUIDE.md) (`02_Commercial_PCB_Edition/`)
Best for **small-batch production (25–500+ units)**, commercial durability, and **<60-second assembly**.
- **DRC-Verified Ø31.2 mm Circular 2-Layer PCB** ([`pcb/`](02_Commercial_PCB_Edition/pcb/)):
  - Native KiCad 7 project (`LED_BottleCap_Commercial.kicad_pcb`) verified with **0 DRC errors & 0 unconnected pads** ([`drc_report.txt`](02_Commercial_PCB_Edition/pcb/drc_report.txt)).
  - 1-click JLCPCB manufacturing package: [`Gerber_LED_BottleCap_v1.zip`](02_Commercial_PCB_Edition/pcb/Gerber_LED_BottleCap_v1.zip), [`BOM_JLCPCB.csv`](02_Commercial_PCB_Edition/pcb/BOM_JLCPCB.csv), and [`CPL_JLCPCB.csv`](02_Commercial_PCB_Edition/pcb/CPL_JLCPCB.csv).
  - Features USB-C 16P (`HRO TYPE-C-31-M-12`, `C165948`) with true USB-C PD 5.1 kΩ CC1/CC2 pulldowns, `TP4054` charger pre-set to safe **100 mA**, red charging indicator LED, dead-center 8×8 mm latching switch, twin upward 0805 LEDs, dual-footprint downward LED (`D3_TH` + optional `D3_SMD`), and **`LIGHTENING`** silkscreen branding.
- **M2 Screw-Locked Commercial Enclosure** ([`cad/`](02_Commercial_PCB_Edition/cad/)):
  - **3× M2×8 mm flush stainless countersunk screws** (`DIN 965`) lock the translucent diffuser lid solidly to the Cap Body.
  - **Two-stage USB-C plug-boot recess** clicks cleanly even with thick overmolded USB-C cables.
  - **Keyed 3-boss drop-in PCB shelf** eliminates all plastic trays and hand wiring.
  - 5 single-body watertight STLs + 3 pre-plated Bambu Studio `.3mf` plates across all three bottle thread standards.

---

## Food-Contact Safety & Leak-Proof Seal

All Cap Bodies in both editions include a built-in **`2.05–2.28 mm` unthreaded ceiling seat** directly above the top bottle thread to captively retain a **Clear FDA Food-Grade Silicone Barrier Disc** (FDA 21 CFR 177.2600, Shore 50A–60A):
- **`Ø27 × 1.5 mm`** — fits **both** `PCO 1881 (28 mm)` and `Poland Spring (26.7 mm)`
- **`Ø29.5 × 1.5 mm`** — fits `Still Water 29/25`

Flex the disc past the threads in 2 seconds and it locks captively behind the top thread — water and the bottle rim only contact smooth, non-porous, washable food-grade silicone while LED light shines crystal-clear straight into the bottle.

---

## Quick Start & Bambu Lab A1 Print Settings

```bash
git clone https://github.com/ThoroFair/lightening-in-a-bottle-cap.git
```

| Setting | Recommended Value |
|---|---|
| **Filament** | **PETG** or **colorFabb XT** (FDA food-contact natural/clear with A1's stock stainless steel nozzle) |
| **Layer Height** | `0.16 mm` |
| **Wall Loops** | `3` walls |
| **Sparse Infill** | `15% Gyroid` (`100%` on Diffuser Lid for cleanest glow) |
| **Bed Adhesion** | `Outer brim only` (`6 mm` width, `0.1 mm` gap) on Cap Body |
| **Quality** | `Avoid crossing wall: ON` |
| **Supports** | **OFF** *(45° printable buttress threads + 3-layer 0.48 mm sacrificial ceiling bridge)* |
