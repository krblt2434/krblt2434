# 6. PCB and Mechanical Design

## 6.1 Modular structure

Like the Cube, TULPAR is designed as a **core module + carrier board**.

- **Core (44 × 44 mm):** FMU, IO MCU, sensors, FRAM, microSD, LDOs. It sits in an aluminium case and is separated from the carrier by damping foam.
- **IMU sub-board (22 × 22 mm):** 3 IMUs and the heater. Attached to the core with a rigid-flex connection and isolated with silicone dampers (Shore 30A).
- **Carrier (94 × 46 mm):** connectors, power input, buck converter, CAN/Ethernet PHY. Different carriers can be made for different vehicles (multicopter, VTOL, rover, marine).
- **Board-to-board connection:** 2× Hirose DF40C-100DS (100 pin, 0.4 mm pitch).

## 6.2 Layer stack (core, 8 layers, 1.6 mm, FR-4 Tg170)

| Layer | Use |
|---|---|
| L1 | Components, high-speed signals (SDMMC, RMII) |
| L2 | Solid GND |
| L3 | Signal (SPI, I²C) |
| L4 | 3V3 power regions (separate FMU / SENS1-4 islands) |
| L5 | 5V / VBAT |
| L6 | Signal (UART, PWM) |
| L7 | Solid GND |
| L8 | Components (bottom), FRAM, LDOs |

The 0.65 mm pitch of the UFBGA176 is manageable without via-in-pad: 0.2 mm vias and 0.1 mm track/space are used (class 3 fabricator).

## 6.3 Placement rules

1. The **compass (RM3100)** must be at least 15 mm away from the heater, power inductors and high-current tracks. The heater current must return as a twisted pair.
2. The **barometers** are covered with open-cell foam and shielded from light and airflow. The ICP-20100 and BMP581 are placed in opposite corners of the board.
3. The **IMUs** are placed close to the sub-board's centre of mass with aligned axes. The area under each is filled with GND; each 3V3 island is separate.
4. The **16 MHz crystal** is placed within 5 mm of the FMU and surrounded by a GND ring.
5. **RMII tracks** must be 50 Ω single-ended and length matched within ±2 mm. The REF_CLK track is kept as short as possible.
6. **USB D+/D-** are routed as 90 Ω differential.
7. **CAN_H/CAN_L** are routed as 120 Ω differential, with the transceiver close to the connector.
8. On every external connector pin, the ESD diode is placed directly behind the connector.

## 6.4 Enclosure

- CNC aluminium 6061-T6 core case, anodized. It also serves as the EMI shield.
- The carrier cover is PA12-CF (SLS).
- Mounting: 4× M3, 30.5 mm and 45 mm hole patterns.
