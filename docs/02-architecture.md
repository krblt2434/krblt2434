# 2. System Architecture

## 2.1 Block diagram

```mermaid
flowchart LR
  subgraph PWR[Power section]
    P1[POWER1] --> OR[LTC4417<br/>3-input prioritized<br/>ideal diode]
    P2[POWER2] --> OR
    P3[POWER3 / battery buck] --> OR
    USB[USB-C] --> OR
    OR --> V5[VDD_5V]
    V5 --> LDOFMU[3V3 FMU LDO]
    V5 --> LDOS1[3V3 SENS1]
    V5 --> LDOS2[3V3 SENS2]
    V5 --> LDOS3[3V3 SENS3]
    V5 --> LDOS4[3V3 SENS4]
    V5 --> HIP[5V HIPOWER 2.5A]
    V5 --> PER[5V PERIPH 1.5A]
  end

  subgraph CORE[Core module]
    FMU[STM32H753<br/>480 MHz]
    subgraph ISO[Isolated, heated IMU sub-board]
      IMU1[ICM-45686] -- SPI1 --- FMU
      IMU2[ICM-42688-P] -- SPI2 --- FMU
      IMU3[BMI088] -- SPI3 --- FMU
      HTR[Heater 45°C]
    end
    BARO1[ICP-20100] -- I2C4 --- FMU
    MAG[RM3100] -- I2C4 --- FMU
    SE[ATECC608B] -- I2C4 --- FMU
    BARO2[BMP581] -- I2C2 --- FMU
    FRAM[FRAM 32KB] -- SPI5 --- FMU
    SD[microSD] -- SDMMC2 --- FMU
    IO[STM32F103 IO MCU] -- USART6 1.5 Mbit --- FMU
  end

  FMU -- RMII --> PHY[LAN8742A] --> ETH[Ethernet]
  FMU -- FDCAN1/2 --> CAN[2× TCAN1044V] --> CANP[CAN1 / CAN2]
  FMU --> UARTS[TELEM1-3, GPS1-2, SERIAL6, DEBUG]
  FMU --> FPWM[FMU PWM 1-8]
  IO --> IPWM[IO PWM 1-8]
  IO --> RC[RC IN: SBUS/PPM/DSM]
```

## 2.2 Design principles

1. **Eliminate common failure modes.** Each IMU is a different model, sits on its own SPI bus and is powered from its own LDO. One sensor locking up its bus or pulling down its rail does not affect the others. The barometers also come from different vendors and sit on different I²C buses.
2. **Recoverability.** The FMU can switch the four sensor rails off and on. A hung sensor is recovered with a power cycle before flight.
3. **Independent failsafe.** If the FMU locks up, the IO MCU can pass the RC input straight to the outputs (manual override for fixed wing).
4. **Thermal stability.** The IMU sub-board is held at 45 °C, so even at -40 °C the gyro bias stays at its calibration temperature.
5. **Software compatibility.** The pin map follows the open FMUv6X standard. The board goes into ArduPilot and PX4 with minimal changes.

## 2.3 Bus allocation

| Bus | Devices | Speed |
|---|---|---|
| SPI1 | ICM-45686 (IMU1) | 8 MHz |
| SPI2 | ICM-42688-P (IMU2) | 8 MHz |
| SPI3 | BMI088 accel + gyro (IMU3) | 10 MHz |
| SPI4 | Expansion connector (ADIS16470 etc.) | — |
| SPI5 | FM25V02A FRAM | 8 MHz |
| I2C4 (internal, #0) | ICP-20100 (0x64), RM3100 (0x20), ATECC608B (0x60) | 400 kHz |
| I2C1 (external, #1) | GPS1 connector | 400 kHz |
| I2C2 (internal, #2) | BMP581 (0x46), INA228 ×2 (0x40/0x41) | 400 kHz |
| I2C3 (external, #3) | GPS2 + I2C connector | 400 kHz |
| SDMMC2 | microSD | 50 MHz, 4 bit |
| USART6 | IO MCU | 1.5 Mbit/s |
| RMII | LAN8742A | 100 Mbit/s |
| FDCAN1/2 | CAN1, CAN2 | 1 Mbit/s (FD: 5 Mbit/s) |
