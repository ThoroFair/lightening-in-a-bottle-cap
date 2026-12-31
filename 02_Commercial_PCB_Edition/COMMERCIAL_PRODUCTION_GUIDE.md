# Lightening in a Bottle Cap — Commercial PCB & Screw-Locked Edition

This is **Section 2** of the **Lightening in a Bottle Cap** (`ThoroFair/lightening-in-a-bottle-cap`) project: a production-ready upgrade engineered for small-batch manufacturing, fast (<60 second) assembly, and commercial durability.

It pairs a **DRC-verified Ø31.2 mm circular 2-layer SMT PCB** (ready for direct 1-click upload to JLCPCB or PCBWay) with a **3-screw M2-locked 3D-printed enclosure** for the Bambu Lab A1 across all three standard water bottle neck threads.

---

## Visual Engineering Previews

![Commercial PCB Top and Bottom Layout](docs/commercial_pcb_layout_preview.png)

![Commercial 4-Part Exploded Assembly](docs/commercial_cap_3d_preview.png)

![Commercial Engineering Cutaway Blueprint](docs/commercial_pcb_cap_blueprint.png)

---

## Key Upgrades Over the DIY Hand-Wired Edition

| Feature | DIY Hand-Wired Edition (Section 1) | Commercial PCB Edition (Section 2) |
|---|---|---|
| **Electronics** | Separate TP4056 board + hand-wired resistors/LEDs | **Single Ø31.2 mm circular SMT PCB** (USB-C + TP4054 + LEDs) |
| **USB-C Port Compatibility** | Basic micro/USB-C breakout (many lack CC resistors) | **True USB-C PD compatible** (HRO 16P + dual 5.1 kΩ CC1/CC2) |
| **USB-C Physical Fit** | Single slot | **Two-stage plug-boot recess** (clicks with thick Apple/Anker plugs) |
| **LiPo Charge Current** | 1000 mA default (must swap SMD resistor manually) | **Factory-set 100 mA** (`R3 = 10 kΩ`, safe for 100–150 mAh LiPos) |
| **Lid Retention** | Twist-on 3D-printed M36 threads | **3× M2×8 mm flush stainless countersunk screws** (tamper/vibration-proof) |
| **PCB Alignment** | Hand-glued into separate plastic tray | **Direct drop-in keyed shelf** (3 perimeter notches lock onto screw bosses) |
| **Profile (Poland Spring)** | Ø40.0 × 37.5 mm | **Ø38.6 × 35.1 mm** (slimmer & shorter, 3 printed parts instead of 4) |
| **Assembly Time** | ~15–20 minutes | **<60 seconds** (solder switch + battery, drop PCB, drive 3 screws) |

---

## 1. Custom Circular PCB — Ordering from JLCPCB (Step-by-Step)

All manufacturing files live in [`commercial_pcb_edition/pcb/`](pcb) and passed native **KiCad 7.0.11 DRC with 0 errors and 0 unconnected pads**:

- **Gerber + Excellon Drill ZIP**: [`Gerber_LED_BottleCap_v1.zip`](pcb/Gerber_LED_BottleCap_v1.zip)
- **JLCPCB Bill of Materials**: [`BOM_JLCPCB.csv`](pcb/BOM_JLCPCB.csv)
- **JLCPCB Pick-and-Place (CPL)**: [`CPL_JLCPCB.csv`](pcb/CPL_JLCPCB.csv)
- **Native KiCad 7 Source**: [`LED_BottleCap_Commercial.kicad_pcb`](pcb/LED_BottleCap_Commercial.kicad_pcb)

### Recommended JLCPCB Order Settings
1. **Upload Gerber**: Upload `Gerber_LED_BottleCap_v1.zip` at [jlcpcb.com](https://jlcpcb.com).
   - **Layers**: `2`
   - **Dimensions**: `31.2 × 31.2 mm` (auto-detected)
   - **PCB Thickness**: `1.6 mm`
   - **PCB Color (Solder Mask)**: **White** *(Pro tip: white solder mask reflects upward & downward LED light, boosting perceived brightness by ~25–30% compared to green or black!)*
   - **Surface Finish**: `LeadFree HASL` (RoHS compliant for commercial retail).
2. **Enable PCB Assembly (PCBA)**:
   - **Assembly Side**: Choose **Top Side Only (Single-Sided Economic PCBA)** to save ~\$15–\$25 in double-sided setup fees!
   - Upload `BOM_JLCPCB.csv` and `CPL_JLCPCB.csv`.
   - On the BOM confirmation screen:
     - Leave **`D3_SMD`** unchecked if ordering **Top-Side Only** (you'll drop a standard 5 mm colored or auto-RGB LED into the `D3_TH` holes during assembly — brighter downward beam!).
     - Or enable **Both Sides** and populate `D3_SMD` if you want 100% machine-assembled LEDs with zero LED soldering.
     - Leave `SW1`, `D3_TH`, and `J2` unchecked (through-hole/wire pads soldered during final assembly).
3. **Verify Component Orientation in JLCPCB's 3D/2D Placement Preview**:
   > [!IMPORTANT]
   > Before clicking Checkout, always inspect JLCPCB's interactive placement viewer for **`J1`** (USB-C shell opening must face the top board edge) and **`U1`** (SOT-23-5 pin 1 dot on the upper-left). Because JLCPCB's tape-and-reel 0° reference occasionally differs by 90°/180° from KiCad footprints, you can rotate any single part directly in their browser viewer in 2 clicks.

### Easy BOM Customizations (No PCB Redesign Needed)
- **Change Glow Color**: Swap `D1, D2` LCSC part number from Emerald Green (`C2297`) to Blue (`C2293`), Warm/Cool White (`C2290`), Red (`C2296`), or Yellow (`C2298`) — all JLCPCB Basic parts! *(If using Red or Yellow LEDs with ~2.0V forward drop, swap `R5, R6, R7` from `100 Ω` `C22775` to `220 Ω` `C22962`.)*
- **Faster Charging for 200 mAh LiPos**: Swap `R3` (`10 kΩ`, `C25804` = **100 mA**) to `5.1 kΩ` (`C23186` = **196 mA**). Keep `10 kΩ` for 100–120 mAh cells (`501220`).

---

## 2. Mechanical Hardware & Final-Assembly Parts List

Per cap (in addition to your assembled PCB):

| Qty | Part | Spec / Source | Batch Cost (50–100 pcs) |
|---|---|---|---|
| **1×** | **3.7V LiPo Battery w/ PCM** | `501220` (100–120 mAh) or `601220` (150 mAh), `<= 5.5 × 12 × 22 mm` | ~\$0.85–\$1.40 |
| **1×** | **Latching Push Switch** | 8×8 mm 6-pin DPDT self-locking (2×3 DIP, 4.5×2.5 mm pitch) | ~\$0.08–\$0.15 |
| **1×** | **Downward 5 mm LED** *(if `D3_SMD` DNP)* | 5 mm ultra-bright color or slow-fade auto-RGB LED | ~\$0.03–\$0.08 |
| **3×** | **M2×8 mm Flat-Head Screws** | Stainless steel DIN 965 / ISO 10642 (90° countersunk, Ø3.8 mm head) | ~\$0.05 total |
| **1×** | **Clear FDA Food-Grade Silicone Barrier Disc** | **`Ø27 × 1.5 mm`** (fits BOTH `PCO 1881 28mm` & `Poland Spring 26.7mm`) · **`Ø29.5 × 1.5 mm`** for `29/25` *(FDA 21 CFR 177.2600 transparent silicone, Shore 50A–60A)* | ~\$0.06–\$0.12 |

> [!TIP]
> **Why This Silicone Disc Is a Game-Changer for Commercial Sales:** Because the bottle cavity includes a dedicated `2.0–2.3 mm` unthreaded ceiling seat above the top thread, the **Ø27 × 1.5 mm** transparent FDA silicone disc snaps in past the threads in 2 seconds and stays **captively retained** (it cannot fall out when unscrewing the bottle). Water and the bottle rim press directly against smooth, non-porous food-grade silicone — making the cap **leak-proof**, **hygienic/washable**, and **optically crystal-clear** for the downward LED with **zero gluing or RTV silicone mess!**

---

## 3. Bambu Lab A1 Print Settings (100% Support-Free)

Pre-plated Bambu Studio `.3mf` files live in [`commercial_pcb_edition/cad/bambu_3mf_plates/`](cad/bambu_3mf_plates):
- [`Commercial_LED_Cap_PolandSpring_26_7mm.3mf`](cad/bambu_3mf_plates/Commercial_LED_Cap_PolandSpring_26_7mm.3mf) *(Poland Spring / 16.9 oz lightweight 3-start — Ø38.6 × 36.5 mm)*
- [`Commercial_LED_Cap_PCO1881_28mm.3mf`](cad/bambu_3mf_plates/Commercial_LED_Cap_PCO1881_28mm.3mf) *(Smartwater / Dasani / soda 28 mm 1-start — Ø38.6 × 37.5 mm)*
- [`Commercial_LED_Cap_StillWater_29_25.3mf`](cad/bambu_3mf_plates/Commercial_LED_Cap_StillWater_29_25.3mf) *(29/25 European & lightweight still water 3-start — Ø38.6 × 35.8 mm)*

| Parameter | Recommended Setting |
|---|---|
| **Filament (Body)** | **PETG** (or FDA food-contact clear/natural PETG / colorFabb XT with A1's stock stainless steel nozzle) |
| **Filament (Diffuser Lid & Button)** | **Translucent Clear/Natural PETG** or **Frosted White PETG** |
| **Layer Height** | `0.16 mm` (crisp bottle threads & M2 countersinks) |
| **Wall Loops** | `3` walls (solid plastic around all three Ø1.75 mm M2 pilot holes) |
| **Supports** | **OFF (None)** — wide `2.3–2.6 mm` flat base ring grips Textured PEI with zero brim; 0.20 mm sacrificial bridge seals the floor bore cleanly |
| **Print Time (A1)** | ~34 minutes per full 3-part cap (~14.5 g total filament) |

---

## 4. 60-Second Production Assembly Workflow

1. **Solder 3 Through-Hole Items to PCB**:
   - Insert `SW1` (8×8 mm latching switch) on the **TOP** side and solder all 6 pins flush.
   - *(If using `D3_TH`)*: Insert the 5 mm LED from the **BOTTOM** side (long anode leg into round pad 2, flat cathode into square pad 1) so the LED dome extends **5.0 mm** below the PCB, then solder and trim leads flush on top.
   - Solder the LiPo red wire to `B+` (square pad) and black wire to `B-` (round pad) on `J2`, tucking the cell cleanly underneath the PCB toward the USB-C half.
2. **Prepare Body & Snap In FDA Silicone Barrier Disc**:
   - Poke out the 0.20 mm sacrificial bridge film in the Ø5.4 mm floor optical bore with a pen tip.
   - From the bottom bottle opening, flex the **`Ø27 × 1.5 mm` Clear FDA Silicone Barrier Disc** (`Ø29.5 × 1.5 mm` for `29/25`) past the threads until it snaps flat against the ceiling pocket — no glue or sealant required!
3. **Drop In & Screw Lock**:
   - Place the LiPo into the under-PCB bay (`+Y` side) and lower the circular PCB straight onto the internal shelf — the **3 perimeter notches automatically align the USB-C port dead-center** in the two-stage sidewall recess.
   - Drop `Commercial_03_Button_Cap` into `Commercial_02_ScrewLock_Diffuser_Lid`, align the 3 lid countersinks with the 3 body bosses, and drive **3× M2×8 mm stainless countersunk screws** until flush.
   - Click the top button to test Dual-Glow & plug in any USB-C PD cable to verify the red charge LED glows softly through the translucent lid!

---

## 5. Scaled Unit Economics (Commercial Batch of 50–100 Units)

| Cost Component | 10-Unit Prototype | 50-Unit Batch | 100-Unit Batch |
|---|---|---|---|
| **JLCPCB Fabricated + Top-SMT PCB** (incl. shipping) | ~\$5.50 | ~\$2.10 | ~\$1.45 |
| **3.7V 501220 LiPo w/ PCM** | \$2.20 | \$1.25 | \$0.95 |
| **8×8 mm Switch + 5 mm LED + 3× M2 Screws** | \$0.45 | \$0.25 | \$0.18 |
| **Clear FDA Silicone Barrier Disc (Ø27×1.5 mm)** | \$0.25 | \$0.12 | \$0.08 |
| **Bambu A1 PETG Filament + Wear** (~14.5 g) | \$0.42 | \$0.36 | \$0.32 |
| **Total Material COGS / Unit** | **~\$8.82** | **~\$4.08** | **~\$2.98** |
| **Target Retail Price** | \$19.99–\$24.99 | \$19.99–\$24.99 | \$19.99–\$24.99 |
| **Gross Margin (before shipping/fees)** | **~58–65%** | **~80–84%** | **~85–88%** |
