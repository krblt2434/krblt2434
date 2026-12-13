# 1. Features and Comparison with Cube Orange+

TULPAR H7 is an ArduPilot/PX4 compatible flight controller that matches everything the Cube Orange+ offers and goes beyond it in the areas below.

## 1.1 Comparison table

| Feature | Cube Orange+ | **TULPAR H7** | Difference |
|---|---|---|---|
| Main processor | STM32H757 (M7 @ 400 MHz) | **STM32H753IIK6 (M7 @ 480 MHz)**, hardware AES/HASH | +20% clock, crypto accelerator |
| Flash / RAM | 2 MB / 1 MB | 2 MB / 1 MB | equal |
| IO processor | STM32F103 | STM32F103 (8 MHz crystal, within datasheet) | equal, crystal within specification |
| Number of IMUs | 3 | **3, three different models, three separate SPI buses, three separate LDOs** | no common failure mode |
| IMU models | ICM-45686, ICM-42688-P ×2 | **ICM-45686 + ICM-42688-P + BMI088** | BMI088 is very vibration robust |
| Barometer | 2× MS5611 (same model) | **ICP-20100 + BMP581** (different vendors, different I²C buses) | ±0.5 Pa noise, no common failure |
| Internal compass | AK09916 | **RM3100** (magneto-inductive, 13 nT resolution) | much lower noise |
| IMU heater / isolation | Yes | Yes (45 °C PID, damped sub-board) | equal |
| PWM outputs | 14 (8 MAIN + 6 AUX) | **16** (8 IO + 8 FMU) | +2 |
| Bidirectional DShot | FMU channels | FMU 1-6 + IO 1-8 | more RPM telemetry |
| Serial ports (UART) | 6 | **8** (3 with RTS/CTS flow control) + debug | +2 |
| CAN | 2 | 2 × CAN FD (TCAN1044V, 5 Mbit/s) | FD-capable transceivers |
| Ethernet | No | **100BASE-TX (LAN8742A)** | companion computer / network |
| USB | 1 | 1 (USB-C) + second virtual port (SLCAN/MAVLink) | |
| Power inputs | 2 + USB | **3 + USB**, LTC4417 prioritized ideal diode | +1 redundancy |
| Power measurement | Analog | **Digital INA228** (20 bit, 85 V) | much more accurate |
| Parameter storage | FRAM | FRAM 32 KB | equal |
| Logging | microSD | microSD (SDMMC 4-bit) | equal |
| Security / identity | — | **ATECC608B** secure element (optional) | signed firmware / Remote ID |
| Sensor rail power cycling | Partial | **4 independent LDOs, switchable in software** | a hung sensor can be recovered |
| Bootloader | DFU + USB | DFU + USB + TELEM + **update from SD card** | field updates |

## 1.2 Electrical characteristics (target)

| Parameter | Value |
|---|---|
| Power input (POWER1/2/3) | 4.75 – 5.7 V (from a power module) |
| Direct battery input (POWER3, backup) | 2S – 14S (7 – 60 V), 5.3 V / 1 A buck |
| USB input | 5 V, bench testing only |
| Servo rail | 0 – 10.5 V (monitored, not powered by the board) |
| Total 5 V output (HIPOWER) | 3 A, current limited (AP22814B), over-current flag |
| Peripheral 5 V (PERIPH) | 3 A, current limited (AP22814B) |
| Typical consumption | ~1.8 W (heater off), ~3 W (heater on, -20 °C) |
| Operating temperature | -40 … +85 °C |
| Weight (target) | Core 38 g, 95 g with carrier |
| Size (target) | Core 44 × 44 × 18 mm, carrier 94 × 46 mm |

## 1.3 Software support

- **ArduPilot**: `firmware/ardupilot/TulparH7/hwdef.dat` (validated with ArduPilot's own hwdef processor, see `tools/validate_hwdef.sh`).
- **PX4**: the pin map is compatible with FMUv6X, so it can be ported starting from the `px4_fmu-v6x` target (the sensor list in `boards/px4/fmu-v6x/init/rc.board_sensors` must be changed).
