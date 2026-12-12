# 2. Sistem Mimarisi

## 2.1 Blok diyagramı

```mermaid
flowchart LR
  subgraph PWR[Güç bölümü]
    P1[POWER1] --> OR[LTC4417<br/>3 girişli öncelikli<br/>ideal diyot]
    P2[POWER2] --> OR
    P3[POWER3 / batarya buck] --> OR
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

  subgraph CORE[Çekirdek modül]
    FMU[STM32H753<br/>480 MHz]
    subgraph ISO[İzole, ısıtmalı IMU alt kartı]
      IMU1[ICM-45686] -- SPI1 --- FMU
      IMU2[ICM-42688-P] -- SPI2 --- FMU
      IMU3[BMI088] -- SPI3 --- FMU
      HTR[Isıtıcı 45°C]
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

## 2.2 Tasarım ilkeleri

1. **Ortak arıza modunu yok etmek.** Her IMU farklı modeldir, ayrı SPI hattındadır ve ayrı LDO'dan beslenir. Bir sensörün veri yolunu kilitlemesi veya rayı çekmesi diğerlerini etkilemez. Barometreler de farklı üreticiden ve farklı I²C hatlarındadır.
2. **Kurtarılabilirlik.** Dört sensör rayı FMU tarafından kapatılıp açılabilir. Takılan bir sensör uçuş öncesinde güç döngüsüyle kurtarılır.
3. **Bağımsız failsafe.** IO MCU, FMU kilitlenirse RC girişini doğrudan çıkışlara aktarabilir (sabit kanat için manuel geçiş).
4. **Isıl kararlılık.** IMU alt kartı 45 °C'de tutulur. Bu sayede -40 °C'de bile jiroskop sapması kalibrasyon sıcaklığında kalır.
5. **Yazılım uyumluluğu.** Pin haritası açık FMUv6X standardını izler. Kart, ArduPilot ve PX4'e minimum değişiklikle girer.

## 2.3 Veri yolu tahsisi

| Veri yolu | Cihazlar | Hız |
|---|---|---|
| SPI1 | ICM-45686 (IMU1) | 8 MHz |
| SPI2 | ICM-42688-P (IMU2) | 8 MHz |
| SPI3 | BMI088 ivme + jiro (IMU3) | 10 MHz |
| SPI4 | Genişleme konnektörü (ADIS16470 vb.) | — |
| SPI5 | FM25V02A FRAM | 8 MHz |
| I2C4 (dahili, #0) | ICP-20100 (0x64), RM3100 (0x20), ATECC608B (0x60) | 400 kHz |
| I2C1 (harici, #1) | GPS1 konnektörü | 400 kHz |
| I2C2 (dahili, #2) | BMP581 (0x46), INA228 ×2 (0x40/0x41) | 400 kHz |
| I2C3 (harici, #3) | GPS2 + I2C konnektörü | 400 kHz |
| SDMMC2 | microSD | 50 MHz, 4 bit |
| USART6 | IO MCU | 1,5 Mbit/s |
| RMII | LAN8742A | 100 Mbit/s |
| FDCAN1/2 | CAN1, CAN2 | 1 Mbit/s (FD: 5 Mbit/s) |
