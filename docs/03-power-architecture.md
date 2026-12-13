# 3. Power Architecture

## 3.1 Power tree

```
POWER1 (5V, INA228 #1) ──┐
POWER2 (5V, INA228 #2) ──┼─► LTC4417 prioritized ideal diode ──► VDD_5V_IN ──► TVS (SMBJ6.0A) + 22 µF
POWER3 / BUCK (LMR36510, 7–60V → 5.3V, 1 A) ─┤ (priority: P1 > P2 > P3)
USB-C VBUS (PMEG3050EP Schottky, lowest priority) ┘    nVALID1..3 → FMU (PG1..PG3)

VDD_5V_IN ─┬─► TLV75733P  3V3_FMU   (1 A)     FMU + IO MCU + FRAM + ETH PHY
           ├─► TPS7A2033  3V3_SENS1 (PI11 EN)  ICM-45686
           ├─► TPS7A2033  3V3_SENS2 (PF4 EN)   ICM-42688-P
           ├─► TPS7A2033  3V3_SENS3 (PE7 EN)   BMI088
           ├─► TPS7A2033  3V3_SENS4 (PG8 EN)   ICP-20100, BMP581, RM3100
           ├─► TPS22918   3V3_SD    (PC13 EN)  microSD
           ├─► AP22814B   5V_HIPOWER 3 A   (PG10 nEN, PF13 nOC)  TELEM1, GPS1, CAN1
           ├─► AP22814B   5V_PERIPH  3 A   (PG4 nEN, PE15 nOC)   TELEM2/3, GPS2, CAN2, I2C, ETH
           └─► Heater: 2× 33 Ω / 1 W, AO3400 MOSFET (PB10) ≈ 1.5 W
```

The servo rail (VSERVO) is **not powered** by the board. It is only measured by the IO MCU and protected by a TVS against voltages above 10.5 V.

## 3.2 Power budget (5 V side)

| Load | Typical | Max. |
|---|---|---|
| STM32H753 @480 MHz | 230 mA | 320 mA |
| STM32F103 | 25 mA | 40 mA |
| 3× IMU | 3 mA | 6 mA |
| Baro ×2 + compass | 2 mA | 5 mA |
| LAN8742A + magnetics | 45 mA | 60 mA |
| 2× CAN transceiver | 10 mA | 140 mA |
| microSD (write) | 30 mA | 100 mA |
| LED + buzzer | 15 mA | 60 mA |
| IMU heater | 0 | 300 mA |
| **Board total** | **≈ 360 mA (1.8 W)** | **≈ 1.0 A** |
| External peripherals | — | 2× 3 A (switch limit) |

## 3.3 Protection

- Reverse polarity and over-voltage protection on every power input (LTC4417 and TVS).
- ESD diodes on USB-C (TPD4E05U06).
- Series 22–100 Ω resistors and ESD arrays on all external signals.
- 120 Ω termination on the CAN buses (selectable with a solder jumper) and a common-mode choke.
- Brown-out: STM32 BOR level 3 (2.7 V). A TPS3808 external reset supervisor is also used.
