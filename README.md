# TULPAR H7 — Flight Controller

An open-design flight controller, compatible with ArduPilot and PX4, that **matches every feature of the Pixhawk Cube Orange+ and goes beyond it in many areas**.

Manufacturer: **KARABULUT**

## Highlights

- **STM32H753 @ 480 MHz** main processor (with AES/HASH accelerator) + **STM32F103** independent IO/failsafe processor
- **3 IMUs of different models** (ICM-45686, ICM-42688-P, BMI088). Each sits on its own SPI bus and is powered from its own LDO, on a heated (45 °C), vibration-isolated sub-board.
- **Barometers from 2 different vendors** (ICP-20100 + BMP581), on different I²C buses
- **RM3100** low-noise internal compass (PNI MagI2C + 3 coils, on the board)
- **16 PWM outputs** (bidirectional DShot on 14 channels)
- **8 UARTs**, **2× CAN FD**, **100 Mbit Ethernet**, USB-C, microSD, 32 KB FRAM
- **3 power inputs + USB**, prioritized ideal diode and 20-bit digital power monitoring (INA228)
- 4 independent sensor power rails (can be power-cycled in software), secure element (ATECC608B)
- Modular structure: core module + vehicle-specific carrier board

For a detailed comparison see [docs/01-features.md](docs/01-features.md)

## Repository layout

| Path | Contents |
|---|---|
| [docs/01-features.md](docs/01-features.md) | Features, comparison with Cube Orange+ |
| [docs/02-architecture.md](docs/02-architecture.md) | Block diagram, bus allocation |
| [docs/03-power-architecture.md](docs/03-power-architecture.md) | Power tree, budget, protection |
| [docs/04-pin-map.md](docs/04-pin-map.md) | STM32H753 pin map (generated from the hwdef) |
| [docs/05-connectors.md](docs/05-connectors.md) | Connector pinouts, IO MCU |
| [docs/06-pcb-and-mechanical.md](docs/06-pcb-and-mechanical.md) | Layer stack, placement rules, enclosure |
| [docs/07-test-and-validation.md](docs/07-test-and-validation.md) | Test plan |
| [docs/08-schematic.md](docs/08-schematic.md) | Schematic: sheets, checks, verification list |
| [docs/09-pcb.md](docs/09-pcb.md) | PCB: layers, placement, routing, DRC, manufacturing files, 3D |
| [docs/10-firmware.md](docs/10-firmware.md) | Prebuilt ArduPilot binaries, first flashing, default parameters |
| [hardware/tulpar_schematic.pdf](hardware/tulpar_schematic.pdf) | Schematic PDF (7 sheets) |
| [hardware/kicad/](hardware/kicad/) | KiCad 7 project (`tulpar.kicad_pro`), BOM from the schematic |
| [hardware/schgen/](hardware/schgen/) | Schematic generator (`gen.py`) and checker (`check.py`) |
| [hardware/pcbgen/](hardware/pcbgen/) | PCB generator, routing import, manufacturing and 3D scripts |
| [hardware/fab/](hardware/fab/) | Gerber, drill, pick-and-place, assembly BOM (`tulpar_bom_assembly.csv`) |
| [hardware/MANUFACTURING_NOTES.md](hardware/MANUFACTURING_NOTES.md) | Order/assembly notes for the PCB fabricator and assembler |
| [hardware/3d/](hardware/3d/) | 3D board viewer that runs in the browser |
| [hardware/bom.csv](hardware/bom.csv) | Summary bill of materials (main parts) |
| [firmware/ardupilot/TulparH7/](firmware/ardupilot/TulparH7/) | ArduPilot `hwdef.dat`, `hwdef-bl.dat`, `defaults.parm`, prebuilt binaries (`bin/`) |
| [tools/](tools/) | Validation and pin map generation scripts |

## Building with ArduPilot

Prebuilt binaries are in `firmware/ardupilot/TulparH7/bin/` ([docs/10-firmware.md](docs/10-firmware.md)). To rebuild, a single command:

```bash
tools/build_firmware.sh            # downloads ArduPilot, builds bootloader + copter/plane/rover/sub
```

Building by hand:

```bash
git clone --recursive https://github.com/ArduPilot/ardupilot.git
cp -r firmware/ardupilot/TulparH7 ardupilot/libraries/AP_HAL_ChibiOS/hwdef/
cd ardupilot
Tools/scripts/build_bootloaders.py TulparH7
./waf configure --board TulparH7
./waf copter        # or plane, rover, sub
```

To validate the board definition without building:

```bash
tools/validate_hwdef.sh            # temporarily downloads the required part of ArduPilot
python3 tools/gen_pinmap.py        # refreshes the pin map document when the hwdef changes
```

Tests (KiCad 7 required; an ArduPilot source tree for SITL):

```bash
tools/run_tests.sh                 # schematic, PCB/DRC, SI, manufacturing files, 3D, firmware binaries
tools/run_tests.sh ~/ardupilot      # + default parameters, arming, 10 m takeoff and landing in SITL
```

## Status

| Component | Status |
|---|---|
| Requirements and architecture | ✅ Done |
| ArduPilot hwdef (application + bootloader) | ✅ Validated with the ArduPilot hwdef processor |
| Pin map, power tree, BOM | ✅ Done |
| Schematic (KiCad 7, 6 sheets, 318 components) | ✅ Passed the electrical check. All custom symbols and footprints verified against the datasheets ([8.4](docs/08-schematic.md#84-pre-production-verification-list)) |
| PCB placement (116×86 mm, 8 layers) | ✅ [docs/09-pcb.md](docs/09-pcb.md) |
| PCB routing | ✅ 0 unconnected, 0 DRC errors; USB/CAN/ETH/RMII/SDMMC length checks passed ([9.5](docs/09-pcb.md#95-routing)) |
| Manufacturing files (Gerber, drill, pick-and-place, assembly BOM) | ✅ [hardware/fab/](hardware/fab/) + [manufacturing notes](hardware/MANUFACTURING_NOTES.md); confirm impedance and the 0.15 mm drill with the fabricator when ordering |
| 3D view | ✅ [hardware/3d/](hardware/3d/) |
| Default ArduPilot firmware | ✅ Copter/Plane/Rover/Sub + bootloader, [docs/10-firmware.md](docs/10-firmware.md) |
| Automated tests | ✅ `tools/run_tests.sh`: 25 design/manufacturing/firmware tests, SI report, ArduPilot SITL takeoff and landing |
| Prototype manufacturing and hardware test | ⏳ Once the board is made, per the [docs/07](docs/07-test-and-validation.md) plan |

> **Note:** `APJ_BOARD_ID 7300` is for local development. For official ArduPilot distribution, a board ID must be obtained from the ArduPilot developers.
