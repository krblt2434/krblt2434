# 7. Test and Validation Plan

| # | Stage | Test | Acceptance criterion |
|---|---|---|---|
| 1 | Software | `tools/validate_hwdef.sh` | hwdef + bootloader processed without errors |
| 2 | Bare board | Power rails (under load) | 3V3 ±2%, 5V ±3%, ripple < 20 mVpp |
| 3 | Bare board | Power input switchover (P1→P2→P3) | FMU does not reset, droop < 100 mV |
| 4 | Bootloader | Flash via SWD, DFU, USB | ArduPilot bootloader appears on USB |
| 5 | Firmware | Sensor detection | 3 IMUs, 2 baros, 1 compass in the `INS`/`BARO`/`COMPASS` lists |
| 5a | Firmware | Sensor orientation | Board level with the nose (+X) north: every IMU reads accel Z ≈ −9.8, and X ≈ +9.8 with the nose pointing straight up; fix with `INSn_ROTATION`/hwdef `ROTATION` if needed |
| 5b | Firmware | Compass (RM3100) axes/polarity | Rotating the level board, the heading increases smoothly 0→360°; flipping it over changes the sign of MAG_Z. If Z is inverted, the Z coil is mounted backwards (see `hardware/MANUFACTURING_NOTES.md`) |
| 6 | Firmware | Sensor rail power cycle | Sensor is detected again after SENSn_EN off/on |
| 7 | Firmware | Heater | 45 ±1 °C within 10 min at -20 °C |
| 8 | Firmware | IO failsafe | With the FMU halted, the IO passes RC to the outputs |
| 9 | Interface | All UARTs loopback at 921600 baud | 10⁶ bytes, 0 errors |
| 10 | Interface | CAN1/2, DroneCAN GPS + ESC | Error counter 0 for 1 hour |
| 11 | Interface | Ethernet MAVLink UDP | 100 Mbit link, lossless MAVLink |
| 12 | Interface | 16 PWM + bidirectional DShot600 | Correct timing on the oscilloscope, RPM telemetry read |
| 13 | Environmental | Thermal cycling -40…+85 °C, 50 cycles | No functional loss |
| 14 | Environmental | Vibration (20–2000 Hz, 7.7 g rms) | IMU clip count 0 |
| 15 | EMC | ESD ±8 kV contact (IEC 61000-4-2) | No reset |
| 16 | Flight | Multicopter + VTOL test flights | Normal EKF innovations, IMU consistency < 0.5 m/s² |
