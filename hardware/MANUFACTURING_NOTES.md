# TULPAR H7 — Manufacturing notes (for the PCB fabricator and assembler)

Manufacturer: KARABULUT. This file is also placed in the Gerber package (`fab/tulpar_gerber.zip`) by `export_fab.sh`.

## 1. Printed circuit board

| Property | Value |
|---|---|
| Size | 116 × 86 mm, rectangular (`Edge_Cuts`) |
| Layers | 8 copper, 1.6 mm total, FR-4 TG170 (or equivalent) |
| Layer order | F.Cu (signal) · In1 (GND) · In2 · In3 · In4 · In5 (signal/power) · In6 (GND2) · B.Cu (signal) |
| Copper | Outer 1 oz (35 µm, after plating); inner 0.5 oz, 1 oz preferred for In1/In6 |
| Minimum track / space | 0.10 / 0.10 mm |
| Via | 0.30 mm pad / 0.15 mm drill, through vias only — no blind/buried vias, no micro-vias |
| Via finish | Tented with solder mask; vias under the BGA **may be filled and capped** (IPC-4761 Type VII preferred) |
| Hole to copper | ≥ 0.15 mm |
| Copper to edge | ≥ 0.30 mm |
| Surface finish | ENIG (flat surface needed for the BGA and the 0.4 mm pitch LGA/QFN parts) |
| Solder mask | Green or black, both sides; mask bridges down to 0.08 mm |
| Silkscreen | White, top side |
| Class | IPC-6012 Class 2, 100% electrical test (flying probe) |

### Impedance control (to be written on the order)

| Net | Target | Layer |
|---|---|---|
| USB D+/D− | 90 Ω differential | F.Cu (In1 GND reference) |
| Ethernet TX±/RX± (PHY–magnetics) | 100 Ω differential | F.Cu |
| RMII (including the 50 MHz REF_CLK) | 50 Ω single-ended | F.Cu / inner layer |

The current track widths come from the automatic routing (0.10 mm signal). Once the
fabricator's stack-up (prepreg/core thicknesses, εr) is known, the width and spacing of
these nets must be recalculated; the fabricator may adjust the width with "impedance adjust"
(allow it). Length and pair matching has been verified with `si_report.py`.

## 2. Assembly

* Files: `fab/tulpar_pos.csv` (placement coordinates, mm; origin at the bottom-left corner of
  the board, X to the right, Y up), `fab/tulpar_bom_assembly.csv` (assembly BOM: voltage,
  dielectric, tolerance, assembly type).
* **Single-sided assembly:** all SMD parts are on the top side. No parts on the bottom.
* **THT:** J1 (IO SWD 1.27 mm header), J6 (XT30), J20 (2×8 PWM header), J21 (1×8 servo rail)
  — by hand or selective soldering. J2 (USB-C) is SMD + shell legs: the shell legs need wave/hand soldering.
* **Do not place (DNP):** JP1, JP2 (CAN termination solder jumpers, left open).
* **Stencil:** 0.10–0.12 mm (4–5 mil), laser cut, electropolished. For the 0.4 mm pitch
  UFBGA176 (U1) and MLF-28 (RM3100 ASIC), apertures at the footprint pad size.
* **Profile:** lead-free SAC305, JEDEC J-STD-020; do not exceed the 260 °C peak recommended
  by the manufacturers for the sensors (BMI088, BMP581, ICP-20100, ICM-*).
* **Moisture:** MSL 3 parts (STM32 BGA, IMUs, barometers) must be baked at 125 °C if they
  have been out of the opened packaging for more than 168 hours.

### Part-specific warnings

| Part | Warning |
|---|---|
| U1 STM32H753 (UFBGA176) | **X-ray (AXI)** inspection after assembly: bridges and voids < 25% |
| RM3100 ASIC (U8, PNI 13156) | The exposed pad on the bottom is **not soldered** (no pad in the footprint — PNI user manual) |
| Z coil (PNI 13101) | Polarity mark towards pad 1 (silkscreen ●). If mounted backwards the Z axis reads inverted |
| X/Y coils (PNI 13104) | Look non-polar but orientation matters; place them at the angle in the placement file |
| BMP581 | No mask or copper under the body (datasheet recommendation) — solder must not spread beyond the pads; do not let water/IPA into the pressure port when washing, **no-clean flux** recommended |
| ICP-20100, BMP581 | Do not cover the pressure hole with tape/mask; mask it during conformal coating |
| T1 HX1188NL | Pulse land pattern; body 12.7 mm (longer than a generic SOIC-16W) — check the footprint if an alternative part is chosen |
| C47, C48, C49 (VBAT3) | 100 V parts (7–60 V input) — must not be replaced with lower-voltage parts |

### Passive part selection

* Resistors: 1%, 0402 ≥ 1/16 W (unless the BOM says otherwise).
* Capacitors: follow the **Voltage_min** and **Dielectric** columns in `tulpar_bom_assembly.csv`.
  3V3 rails ≥ 6.3 V, 5 V rails ≥ 10 V, buck bootstrap ≥ 16 V, CAN termination ≥ 50 V.
  ≤ 1 nF and crystal load capacitors C0G/NP0.
  Because of DC bias derating, prefer one voltage class higher for the 10 µF/22 µF 0805 parts.

## 3. Post-assembly checks (can be done at the factory)

1. AOI (whole side) and X-ray for U1.
2. Before applying power, measure for shorts between the rails and GND: VBAT3, VDD_5V_IN, +3V3_FMU, +3V3_SENS1..4 → GND.
3. First power-up from USB with a current-limited (100 mA) 5 V supply; +3V3_FMU = 3.30 V ±3%.

For first power-up, sensor orientation (ROTATION) checks, compass Z polarity and pre-flight
tests, see `docs/07-test-and-validation.md`.

## 4. Datasheet verification

All custom symbols and footprints have been compared with the manufacturer datasheets
(BMI088, ICM-42688-P, ICM-45686, BMP581, ICP-20100, RM3100, HX1188NL, TPS22918).
Details: `docs/08-schematic.md` §8.4. The only confirmation left before ordering: the track
widths of the impedance-controlled nets for the fabricator's stack-up (§1).
