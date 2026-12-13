# 8. Schematic (KiCad 7)

The schematic is kept **as code**: `hardware/schgen/gen.py` generates the KiCad 7 schematic files. The connections of all 118 FMU pins are read directly from `firmware/ardupilot/TulparH7/hwdef.dat`, so firmware and hardware cannot drift apart: if a pin changes in the hwdef, the schematic changes too.

## 8.1 Sheets

| Sheet | File | Contents |
|---|---|---|
| 1 | `tulpar.kicad_sch` | Root sheet (hierarchy) |
| 2 | `fmu.kicad_sch` | STM32H753IIK6, decoupling, 16 MHz crystal, RGB LED, FRAM, HW revision dividers |
| 3 | `sensors.kicad_sch` | ICM-45686, ICM-42688-P, BMI088, ICP-20100, BMP581, RM3100, ATECC608B, IMU heater |
| 4 | `power.kicad_sch` | LTC4417 (3 inputs), LMR36510 buck, 5 LDOs, SD/DSM load switches, AP22814B 5 V rails, TPS3808 |
| 5 | `iomcu.kicad_sch` | STM32F103C8T6, 8 MHz crystal, PWM series resistors, VSERVO/RSSI dividers, RC input |
| 6 | `interfaces.kicad_sch` | LAN8742A + magnetics, 2× CAN FD, USB-C, microSD |
| 7 | `connectors.kicad_sch` | All JST-GH connectors, ESD arrays, servo headers, buzzer |

PDF output: [`hardware/tulpar_schematic.pdf`](../hardware/tulpar_schematic.pdf)

**Summary:** 318 components, 111 BOM line items, 257 connected nets, 147 inter-sheet nets.

## 8.2 Drawing style

A short wire leaves every pin of every component and ends in a net name label. Nets used on more than one sheet become global labels. Unconnected pins are marked NC (✕). This "labelled netlist" style is easy to review and to check automatically. After transfer to the PCB, placement is done in the KiCad PCB editor.

## 8.3 Regenerating and checking

Requirements: KiCad 7 (`kicad-cli`) and the official symbol library (`/usr/share/kicad/symbols`).

```bash
python3 hardware/schgen/gen.py     # generates the schematic, BOM and pin report
python3 hardware/schgen/check.py   # electrical check (below)
kicad-cli sch export pdf -o hardware/tulpar_schematic.pdf hardware/kicad/tulpar.kicad_sch
```

The KiCad 7 command line has no ERC, so `check.py` exports a netlist with `kicad-cli` and checks:

1. **Dangling nets:** single-ended nets are only allowed on pins marked NC.
2. **Drivers:** every net with a `power_in` pin must have a `power_out` or PWR_FLAG.
3. **Output conflicts:** a net must not have more than one push-pull output.
4. **Undriven inputs:** no net may consist of inputs only.
5. **hwdef match:** every FMU pin must be on the same net as its function in hwdef.dat (118/118).

Current result: **no errors**. The checker caught the dangling nets and hwdef mismatches in a deliberately broken copy.

Generated helper files:
- `hardware/kicad/bom_schematic.csv`: full grouped bill of materials from the schematic
- `hardware/kicad/pin_report.csv`: the net each pin connects to (1269 rows)
- `hardware/kicad/tulpar.kicad_sym`: custom symbols

## 8.4 Pre-production verification list

Parts whose pin numbers and balls come from the official KiCad library (STM32H753IIKx, STM32F103C8Tx, LAN8742A, LTC4417, LMR36510, TLV757, AP22814B, TPS3808, ATECC608B, TJA1051T/3 ≡ TCAN1044V, USB-C, microSD) are trusted.

The custom symbols were compared with the manufacturer documents as follows:

| Part | Source | Result |
|---|---|---|
| BMI088 | Official KiCad BMI088 symbol and footprint | **Fixed:** pin 2 is GNDA, not NC (connected to GND). The footprint was wrong (6+2 pads, reversed numbering); replaced with the official `Bosch_LGA-16_4.5x3mm…ClockwisePinNumbering` |
| ICM-42688-P | Official KiCad IIM-42652 symbol (same die, DS-000440) | Pins identical. **Fixed:** pin 7 connected to GND |
| BMP581 | BST-BMP581-DS004 table 28, figure 30, section 8.2 | **Fixed:** pin 1 VDDIO / pin 2 SCK were swapped. Footprint redrawn per the datasheet (3-2-3-2 layout, pad 0.25×0.275 + 25 µm). Address 0x46 (SDO = GND) matches the hwdef |
| ICP-20100 | DS-000416 table 18, figures 9 and 19 | **Fixed:** the pinout was completely different (1 CSB, 2 SCL, 3 VSS, 4 SDA, 5 VDD, 6 SDO/AD0, 7 INT, 8-9 RESV→GND, 10 VDDIO). Footprint redrawn. AD0 tied to VDDIO: address 0x64 (matches the hwdef; the old schematic would have given 0x63) |
| RM3100 | PNI RM3100 user manual Doc 1017252 r06 | **Redesigned:** the placeholder "module" was removed. MagI2C ASIC (MLF-28) + 2× Sen-XY-f + Sen-Z-f, 6× 121 Ω bias resistors, 33 kΩ REXT, 10 µF + 100 nF (figure 4-2). Coil orientation follows the figure 4-4 NED layout (X forward = board +x). Footprints from figures 3-3, 3-6, 3-7. Address 0x20 |
| TPS22918 | Official KiCad TPS22917DBV symbol (same DBV pinout) | Pins identical |
| LTC4417, LAN8742A, STM32H753 | Official symbols | Pins correct. Circuit values (EN/HYS, 49.9 Ω, VCAP) should be reviewed against the application notes |
| ICM-45686 | ICM-45686 datasheet DS-000489 r1.1 (table 10, figure 4, section 10.2) | **Matched:** all 14 pins correct; RESV (2, 3, 7, 10, 11) may be left open. LGA-14 pad centres ±1.1625 / ±0.9125 mm match the datasheet. VDD/VDDIO 100 nF (datasheet table 11) present |
| HX1188NL | Pulse HX1188NL datasheet rev H (PS-2005.001-G) | **Pins matched** (1 TD+, 2 TCT, 3 TD−, 6 RD+, 7 RCT, 8 RD−, 9 RX−, 10 CMT, 11 RX+, 14 TX−, 15 CMT, 16 TX+; 4, 5, 12, 13 unconnected). **Footprint fixed:** the datasheet land pattern (pad 0.76×1.65, centres ±4.255) and the real 12.7 mm body replace the generic SOIC-16W (10.3 mm body, pad 0.6×2.05). The old footprint body overlapped C83; C83 was moved |

Notes:
- The polarity mark of the RM3100 Z coil is next to pad 1 (ZDRVN node). If it is
  mounted backwards the Z axis is mirrored, and this cannot be fixed in software.
  It must be on the post-assembly visual inspection list.
- The orientation of the IMU and compass axes relative to the board (hwdef `ROTATION_*`)
  must be verified at first power-up with ArduPilot's accelerometer and compass calibration
  ([section 7](07-test-and-validation.md)).

## 8.5 Next step: PCB

1. Open `tulpar.kicad_pro` in KiCad and transfer the components to the PCB with *Tools → Update PCB from Schematic*.
2. Draw the custom footprints: ICP-20100, RM3100, the IMU sub-board and the rigid-flex connection.
3. Placement and rules are as in `docs/06-pcb-and-mechanical.md`: 8 layers, UFBGA176 escape routing, RMII/USB/CAN impedance control.
