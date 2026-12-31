# Lightening in a Bottle Cap — DIY Hand-Wired Edition (Bambu Lab A1 Build Guide)

![3D Exploded View — USB-C Rechargeable & Ultra-Slim CR2032](docs/led_bottle_cap_3d_preview.png)

## 1. Design Overview & Footprint Comparison

**Yes — a USB-C rechargeable version fits cleanly in a footprint comparable to a standard sport water-bottle cap!** Both variants feature:
- **Dual-Glow Optics**: 1 downward-facing 5 mm LED shines straight into the water bottle (turning the whole bottle into a glowing lantern) + up to 2 upward-facing 5 mm LEDs illuminate the frosted translucent dome lid with a 4.8 mm diffusion air gap.
- **Dead-Center Tactile Push-Button**: Captive plunger cap snaps onto an 8×8 mm self-locking switch — sits **+1.2 mm proud when OFF** and **+0.2 mm nearly flush when latched ON** (easy to tell by touch in the dark!).
- **Drop-In Switch/LED Tray**: Solder the entire circuit comfortably on your desk, drop the tray in, and twist on the coarse 3-start diffuser lid (no glue, no screws, tool-free access!).
- **100% Support-Free Printing**: Engineered specifically for the **Bambu Lab A1** with 45° thread flanks, stepped internal gussets, and a single-layer `0.20 mm` sacrificial bridge skin across the downward LED bore.

| Feature | Variant A: `USBC_LiPo` (Rechargeable) | Variant B: `CR2032_Slim` (Replaceable) |
| :--- | :--- | :--- |
| **Outer Dimensions** *(Poland Spring)* | **Ø38.0 × 38.7 mm** *(sport-cap size)* | **Ø35.0 × 33.8 mm** *(ultra-compact)* |
| **Outer Dimensions** *(28 mm PCO 1881)* | **Ø38.0 × 39.7 mm** | **Ø35.0 × 34.8 mm** |
| **Outer Dimensions** *(29/25 Still Water)* | **Ø38.0 × 38.0 mm** | **Ø35.0 × 33.1 mm** |
| **Battery** | 3.7V LiPo `502025` (200 mAh), `602020`, or `501525` (150 mAh) | 1× CR2032 3V Coin Cell (225 mAh) — bare or low-profile holder |
| **Charging** | Side-flush USB-C port (`16×12 mm` TP4057 or `10×6 mm` TP4054) | Twist-off top lid to swap battery in 5 seconds |
| **Runtime (2 LEDs @ ~10 mA each)** | **~10–20 hours** per charge | **~12–25 hours** per coin cell |
| **Filament Usage (Full 4-Part Cap)** | ~17 g (~45 min on Bambu A1) | ~14 g (~38 min on Bambu A1) |

![CAD Cutaway Blueprint & Internal Clearance Verification](docs/led_bottle_cap_blueprint.png)

---

## 2. Step 0 — Run the 10-Minute Thread Fit Test Pack First!

US bottled water necks vary by brand and bottling plant (Poland Spring 16.9 oz bottles typically use the lightweight **26.7 mm US 3-start** or **29/25 3-start** finish, whereas Smartwater, Dasani, Fiji, soda bottles, and many 1L bottles use **28 mm PCO 1881 1-start**).

Before printing a full cap, print **`bambu_3mf_plates/Thread_Test_Rings_All3.3mf`** (~10 minutes, ~6 g filament total). Each ring has **notches cut into its top rim** so you can tell them apart immediately:

| Rim Notches | Thread Standard | Typical Bottles | Matching Cap File Suffix |
| :---: | :--- | :--- | :--- |
| **1 Notch** | `26.7 mm US` (PCF-26P / GME 30.23, 3-start) | Classic **Poland Spring**, Pure Life, Deer Park, Aquafina (16.9 oz) | `*_PolandSpring_26_7mm` |
| **2 Notches** | `28 mm PCO 1881` (GME 32.04, 1-start) | **Smartwater**, Dasani, Fiji, Coca-Cola, seltzer, 1L bottles | `*_PCO1881_28mm` |
| **3 Notches** | `29/25` (GME 30.26, 3-start) | Newer ultra-lightweight still water bottles (some Poland Spring / Kirkland) | `*_StillWater_29_25` |

> [!TIP]
> If the test ring feels slightly tight or loose on your specific bottle, adjust `FDM_THREAD_CLEARANCE` (default `0.45 mm`) at the top of [generate_caps.py](generate_caps.py) or apply ±0.05 mm **X-Y Hole Compensation** in Bambu Studio!

---

## 3. Recommended Electronics BOM

### Variant A: USB-C Rechargeable (`USBC_LiPo`)
| Qty | Component | Exact Size / Spec to Order | Approx. Cost |
| :---: | :--- | :--- | :---: |
| **1** | **3.7V LiPo Pouch Battery** *(with built-in BMS protection board!)* | **`502025`** (`25 × 20 × 5 mm`, 200–250 mAh) — *also fits `602020` (200 mAh), `501525` (150 mAh), or `401220` (70 mAh)* | \$2–\$4 |
| **1** | **Mini USB-C 1S LiPo Charger Module** | **`16 × 12 mm` TP4057 USB-C** *(or ultra-mini `10 × 6 mm` TP4054 USB-C)* — **see safety note below!** | \$1–\$2 |
| **1** | **8×8 mm Self-Locking Push Button Switch** | 6-pin DPDT latching tactile switch (`8 × 8 × 8.5 mm` body, `3.3 × 3.3 mm` stem, `~13 mm` total height) | \$0.30 |
| **2–3** | **5 mm Colored Through-Hole LEDs** | Standard Ø5 mm round LED (1 downward into bottle + 1 or 2 upward into dome) | \$0.10 ea |
| **2–3** | **Current-Limiting Resistors** (1/8W or 1/4W) | **Blue/Green/White/Pink LEDs**: `68 Ω – 100 Ω` each · **Red/Yellow/Orange LEDs**: `150 Ω – 220 Ω` each | \$0.05 ea |
| **1** | **Clear FDA Food-Grade Silicone Barrier Disc** | **`Ø27 × 1.5 mm`** (fits BOTH `PCO 1881 28mm` & `Poland Spring 26.7mm`) · **`Ø29.5 × 1.5 mm`** for `29/25` — *snaps captively above top thread; food-safe & leak-proof optical window!* | \$0.10–\$0.25 |
| — | **Hookup Wire** | 28–30 AWG flexible silicone wire | — |

> [!CAUTION]
> **Critical LiPo Charging Current Safety Note:** Many generic TP4056/TP4057 USB-C charger boards ship set to **1000 mA (1A)** charge current, which is **too high** (>1C) for a small 150–250 mAh LiPo pouch cell. Always either:
> 1. Order a **low-current 100–200 mA USB-C LiPo charger** (e.g., 100 mA/200 mA TP4054/TP4057 mini board or Adafruit Micro-LiPo USB-C), **OR**
> 2. Replace the board's `Rprog` SMD resistor with **`6.8 kΩ – 10 kΩ`** (sets safe charge current to ~120–175 mA).
> Always buy a LiPo cell that includes the tiny Kapton-taped **protection PCB (PCM/BMS)** on its leads.

### Variant B: Ultra-Slim CR2032 (`CR2032_Slim`)
| Qty | Component | Exact Size / Spec to Order | Approx. Cost |
| :---: | :--- | :--- | :---: |
| **1** | **CR2032 3V Lithium Coin Cell** | Standard `Ø20 × 3.2 mm` (~225 mAh) | \$0.50 |
| **1** | **Low-Profile CR2032 Holder** *(optional)* | Up to `Ø24 × 4.2 mm` snap-in coin holder *(or use bare cell + copper tape / bent spring leads)* | \$0.50 |
| **1** | **8×8 mm Self-Locking Push Button Switch** | Same 6-pin DPDT latching tactile switch (`8 × 8 × 8.5 mm` body, `3.3 mm` stem) | \$0.30 |
| **2–3** | **5 mm Colored LEDs** | 1 downward + 1 or 2 upward | \$0.10 ea |
| **0–3** | **Resistors** *(for Red/Yellow/Orange only)* | `47 Ω – 68 Ω` for Red/Yellow/Orange; optional (`0–22 Ω`) for Blue/Green/White (CR2032 internal resistance naturally limits current) | \$0.05 ea |
| **1** | **Clear FDA Food-Grade Silicone Barrier Disc** | **`Ø27 × 1.5 mm`** (`PCO 1881` & `Poland Spring`) or **`Ø29.5 × 1.5 mm`** (`29/25`) — *captive food-contact seal & optical window* | \$0.10–\$0.25 |

---

## 4. Wiring Schematics

### Variant A (`USBC_LiPo`)
```mermaid
flowchart LR
    USBC["USB-C Charger (TP4057/4054)<br/>B+ / B-"] -->|"B+ / B-"| BAT["3.7V LiPo (502025)<br/>with built-in BMS"]
    USBC -->|"OUT+ (or B+)"| SW["8x8mm Latching Switch<br/>(Pin 2 -> Pin 3)"]
    SW --> R1["R1 (68-220 ohm)"] --> LED1["Downward 5mm LED<br/>(Bottle Lantern)"]
    SW --> R2["R2 (68-220 ohm)"] --> LED2["Upward 5mm LED #1<br/>(Top Dome Glow)"]
    SW --> R3["R3 (optional)"] --> LED3["Upward 5mm LED #2<br/>(Top Dome Glow)"]
    LED1 --> GND["Charger OUT- / B- (GND)"]
    LED2 --> GND
    LED3 --> GND
```

### Variant B (`CR2032_Slim`)
```mermaid
flowchart LR
    CR["CR2032 3V Cell<br/>(+) Positive"] --> SW["8x8mm Latching Switch<br/>(Pin 2 -> Pin 3)"]
    SW --> R1["R1 (47-68 ohm for Red/Yel;<br/>0-22 ohm for Blu/Grn/Wht)"] --> LED1["Downward 5mm LED"]
    SW --> R2["R2 (same)"] --> LED2["Upward 5mm LED #1"]
    LED1 --> GND["CR2032 (-) Negative"]
    LED2 --> GND
```
*Switch pinout tip:* On a standard 6-pin `8×8 mm` DPDT latching switch (2 rows of 3 pins), use **one row only**: connect incoming `+` to the **middle pin** and outgoing switched `+` to **either outer pin**. Trim the unused 3 pins short and fold the used pins flat so they sit neatly inside the tray's pin recess.

---

## 5. Bambu Lab A1 Print Settings (Bambu Studio)

All `.3mf` plates in [bambu_3mf_plates](bambu_3mf_plates) are pre-oriented flat on the build plate for **zero supports**.

| Setting | Recommended Value (Bambu Lab A1, 0.4 mm Nozzle) | Why |
| :--- | :--- | :--- |
| **Layer Height** | **`0.16 mm Optimal`** *(or `0.12 mm Fine`)* | Razor-sharp bottle & lid threads |
| **Wall Loops** | **3 walls** | Strong thread flanks & watertight barrier floor |
| **Infill** | **15% Gyroid** *(or 100% on `03_Diffuser_Lid` for clearest glow!)* | Even light diffusion through the top dome |
| **Supports** | **OFF (None!)** | All threads/gussets are ≤45°; downward LED hole has a `0.20 mm` built-in bridge skin |
| **Seam Position** | **Aligned** *(or Scarf Joint on Lid)* | Clean outer grip & smooth lid threads |
| **Outer Wall Speed** | **60–80 mm/s** | Keeps small threads dimensionally crisp |
| **Material — Body & Tray** | **PETG** *(preferred near water)* or **PLA** | PETG resists moisture & repeated twisting better than PLA |
| **Material — Diffuser Lid & Button** | **Translucent / Clear / White PETG or PLA** | Turns the entire top crown into a soft glowing halo! *(Print Lid & Button on a separate plate if not using AMS Lite)* |

---

## 6. Step-by-Step Assembly & Waterproofing

1. **Clear the Sacrificial Bridge Skin**: Gently poke through the single `0.20 mm` thin printed membrane at the bottom of the center `Ø5.3 mm` hole in `01_Cap_Body` using a pen tip or small screwdriver.
2. **Install & Seal the Downward LED**: Drop the downward 5 mm LED into the center floor socket so its clear dome projects into the bottle-neck side. Apply a **thin ring of clear 100% silicone sealant (or clear hot glue / UV resin)** around the LED flange inside the top counterbore to make the barrier floor watertight. Bend the two LED leads flat outward along the floor.
3. **Wire on Your Desk**: Solder your `8×8 mm` switch, upward 5 mm LED(s) (pushed up from underneath into `02_Switch_LED_Tray`), resistors, battery, and *(Variant A)* USB-C charger module outside the cap and **click-test** the light!
4. **Drop In Electronics**:
   - Place the LiPo pouch (or CR2032 holder) onto the raised bottom floor rails (downward LED leads run safely underneath!).
   - *(Variant A)* Slide the USB-C charger board along the two side guide rails until the USB-C receptacle sits flush with the pill cutout in the outer wall. Secure with a tiny dot of hot glue on the PCB edge so plugging in a cable never pushes it backward.
   - Align the `-Y` rim notch on `02_Switch_LED_Tray` with the internal key tab in `01_Cap_Body` and drop the tray onto its stepped ledge.
5. **Assemble Captive Button & Screw On Diffuser Lid**:
   - Drop `04_Button_Cap` into the center hole of `03_Diffuser_Lid` from the underside (its `Ø13.8 mm` flange locks captive behind the collar!).
   - Screw `03_Diffuser_Lid` onto `01_Cap_Body` (~¾ turn until snug) — the button socket naturally aligns over the `8×8 mm` switch stem. Click to test!
6. **Snap In the Clear FDA Food-Grade Silicone Barrier Disc**: Flex a **`Ø27 × 1.5 mm`** clear food-grade silicone disc (`Ø29.5 × 1.5 mm` for `29/25`) past the internal bottle threads into the dedicated `2.0+ mm` ceiling pocket at the top of the bottle cavity. It locks captively behind the top thread so it cannot fall out, creates a **leak-proof bottle seal**, lets the downward LED shine crystal-clear into the bottle, and ensures drinking water only contacts smooth, washable FDA silicone! *(Tip: you can also punch your own discs cleanly from an FDA-certified 1.5 mm clear silicone sheet using a 27 mm hollow leather/gasket punch.)*

> [!NOTE]
> **Food-Contact & Cleaning Care:** With the Clear FDA Silicone Barrier Disc snapped in place, the bottle mouth seals directly against non-porous food-grade silicone rather than 3D-printed layer lines. For best hygiene, print the Cap Body in **natural/clear food-contact PETG** (with the A1's stock lead-free stainless steel nozzle), pop the silicone disc out periodically to wash with warm soapy water, and hand-rinse only (do not dishwasher the cap).
