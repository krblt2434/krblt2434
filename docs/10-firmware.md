# 10 — Default Firmware (ArduPilot)

TULPAR H7 runs on ArduPilot's ChibiOS HAL. The board definition is in
`firmware/ardupilot/TulparH7/` and the compiled default firmware is in
`firmware/ardupilot/TulparH7/bin/`.

## 10.1 Prebuilt binaries

| File | Contents |
|---|---|
| `TulparH7_bl.bin` / `.hex` | Bootloader (H7, 128 KB sector 0). Flashed the first time via SWD or STM32 DFU |
| `arducopter.apj` | Multirotor / helicopter |
| `arduplane.apj` | Fixed wing / VTOL |
| `ardurover.apj` | Ground vehicle / boat |
| `ardusub.apj` | Underwater vehicle |
| `SHA256SUMS` | Integrity checksums |

Source: ArduPilot `master` @ `5e0714da`, `APJ_BOARD_ID 7300`.
USB descriptors: manufacturer **KARABULUT**, product **TULPAR-H7** (bootloader: TULPAR-H7-BL).

| Vehicle | Flash used | Free flash (of 2 MB) |
|---|---|---|
| Copter | 1 678 240 B | 287 840 B |
| Plane | 1 667 888 B | 298 192 B |
| Rover | 1 538 344 B | 427 736 B |
| Sub | 1 517 304 B | 448 776 B |

## 10.2 First flashing

1. **Bootloader:** tie the BOOT0 test point (TP1) to 3V3 and enter DFU mode over USB-C, or
   flash through the DEBUG (SWD) connector:
   ```bash
   dfu-util -a 0 -s 0x08000000:leave -D TulparH7_bl.bin
   # or
   openocd -f interface/stlink.cfg -f target/stm32h7x.cfg \
     -c "program TulparH7_bl.hex verify reset exit"
   ```
2. **Application:** after a restart the ArduPilot bootloader appears on USB.
   Select the `.apj` with *Load custom firmware* in Mission Planner or *Custom firmware file*
   in QGroundControl, or upload it from the command line:
   ```bash
   python3 ardupilot/Tools/scripts/uploader.py arducopter.apj
   ```
3. Later updates only need the `.apj`; the bootloader stays in place.

## 10.3 Embedded default parameters (`defaults.parm`)

These values are embedded in the firmware's ROMFS. The parameters return to them
when the user parameters are reset.

| Parameter | Value | Meaning |
|---|---|---|
| `NET_ENABLE`, `NET_DHCP` | 1, 0 | Ethernet on, static IP |
| `NET_IPADDR0..3`, `NET_NETMASK` | 192.168.144.14 /24 | Board address |
| `NET_P1_TYPE`, `NET_P1_PROTOCOL`, `NET_P1_PORT` | 2, 2, 14550 | UDP server, MAVLink2 |
| `CAN_P1_DRIVER`, `CAN_P2_DRIVER` | 1, 1 | DroneCAN on both CAN buses |
| `SERIAL1_PROTOCOL/BAUD` | 2 / 921 | TELEM1, MAVLink2, 921600 baud |
| `SERIAL2_PROTOCOL/BAUD` | 2 / 57 | TELEM2, MAVLink2, 57600 baud (radio) |
| `SERIAL3_PROTOCOL`, `SERIAL4_PROTOCOL` | 5, 5 | GPS1, GPS2 |
| `EK3_IMU_MASK`, `INS_ENABLE_MASK` | 7, 7 | All three IMUs in EKF3 |
| `BRD_HEAT_TARG` | 45 | IMU heater target (°C) |

Parameter names and value meanings were verified in the ArduPilot source (`AP_Networking`,
`AP_SerialManager`, `AP_BoardConfig`).

To connect a ground station, give the computer an address in 192.168.144.x/24 and
connect with `udpout:192.168.144.14:14550`. USB and TELEM1 can be used at the same time.

## 10.4 Building from source

```bash
tools/build_firmware.sh                 # clones into build/ardupilot and builds everything
tools/build_firmware.sh ~/ardupilot copter
```

The script copies the hwdef files into the ArduPilot tree and then runs, in order:
bootloader → `waf configure` → vehicles. It then copies the outputs to `bin/` and
updates `SHA256SUMS`.

**Compiler note:** ArduPilot is officially built with `gcc-arm-none-eabi 10`.
These binaries were built with Ubuntu's `arm-none-eabi-gcc 13.2`. GCC 13 reports
`-Werror=address` in ChibiOS `hal_mac_lld.c`, so when the script detects GCC > 10 it does
two things: adds `-Wno-error=address` to `CWARN` in the local tree and configures with
`--disable-Werror`. For a flight-ready release, use the GCC 10 toolchain recommended by ArduPilot.

## 10.4.1 SITL test

[tools/sitl_test.py](../tools/sitl_test.py) runs ArduPilot SITL (Copter) with the Tulpar
defaults:

1. Starts SITL with `copter.parm` + `TulparH7/defaults.parm`.
2. Reads every parameter one by one and compares it with the value in the file.
3. Arms in GUIDED mode, takes off to 10 m, lands with LAND and disarms.

```bash
tools/sitl_test.py <ardupilot-source>      # or: tools/run_tests.sh <ardupilot-source>
```

Last run:

| Step | Result |
|---|---|
| Default parameters | 14/21 correct. The other 7 parameters exist only on the real board (NET_* network settings, BRD_HEAT_TARG). They are missing in SITL and reported as INFO |
| Pre-arm checks and arming | ✅ |
| 10 m takeoff | ✅ 9.0 m |
| Land and disarm | ✅ |

SITL shows that the flight software runs with the Tulpar defaults without breaking takeoff
and landing. It does not validate real sensor, driver and hardware behaviour: those are
tested on the manufactured board with the plan in [section 7](07-test-and-validation.md).

## 10.5 Board ID

`APJ_BOARD_ID 7300` is for local development only. To get into the official ArduPilot builds
(firmware.ardupilot.org), request an ID from the ArduPilot developers through
`Tools/AP_Bootloader/board_types.txt` and submit the hwdef in a PR.

## 10.6 To do once the hardware is validated

- Sensor orientations (`ROTATION_*`): confirm on the prototype with ArduPilot's *accelerometer
  orientation* check. The PCB layout is in [09-pcb.md](09-pcb.md).
- The ICM-45686 driver is part of ArduPilot's `Invensensev3` family; check its ID
  (WHO_AM_I) at first power-up.
- The RM3100 and BMP581/ICP-20100 addresses match the schematic; confirm them with an I2C scan.
