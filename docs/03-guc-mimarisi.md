# 3. Güç Mimarisi

## 3.1 Güç ağacı

```
POWER1 (5V, INA228 #1) ──┐
POWER2 (5V, INA228 #2) ──┼─► LTC4417 öncelikli ideal-diyot ──► VDD_5V_IN ──► TVS (SMBJ6.0A) + 22 µF
POWER3 / BUCK (LMR36510, 7–60V → 5.3V, 1 A) ─┤ (öncelik: P1 > P2 > P3)
USB-C VBUS (PMEG3050EP Schottky, en düşük öncelik) ┘    nVALID1..3 → FMU (PG1..PG3)

VDD_5V_IN ─┬─► TLV75733P  3V3_FMU   (1 A)     FMU + IO MCU + FRAM + ETH PHY
           ├─► TPS7A2033  3V3_SENS1 (PI11 EN)  ICM-45686
           ├─► TPS7A2033  3V3_SENS2 (PF4 EN)   ICM-42688-P
           ├─► TPS7A2033  3V3_SENS3 (PE7 EN)   BMI088
           ├─► TPS7A2033  3V3_SENS4 (PG8 EN)   ICP-20100, BMP581, RM3100
           ├─► TPS22918   3V3_SD    (PC13 EN)  microSD
           ├─► AP22814B   5V_HIPOWER 3 A   (PG10 nEN, PF13 nOC)  TELEM1, GPS1, CAN1
           ├─► AP22814B   5V_PERIPH  3 A   (PG4 nEN, PE15 nOC)   TELEM2/3, GPS2, CAN2, I2C, ETH
           └─► Isıtıcı: 2× 33 Ω / 1 W, AO3400 MOSFET (PB10) ≈ 1,5 W
```

Servo rayı (VSERVO) karttan **beslenmez**. Yalnızca IO MCU tarafından ölçülür ve 10,5 V üzerindeki gerilimlere karşı TVS ile korunur.

## 3.2 Güç bütçesi (5 V tarafı)

| Tüketici | Tipik | Maks. |
|---|---|---|
| STM32H753 @480 MHz | 230 mA | 320 mA |
| STM32F103 | 25 mA | 40 mA |
| 3× IMU | 3 mA | 6 mA |
| Baro ×2 + pusula | 2 mA | 5 mA |
| LAN8742A + manyetik | 45 mA | 60 mA |
| 2× CAN transceiver | 10 mA | 140 mA |
| microSD (yazma) | 30 mA | 100 mA |
| LED + buzzer | 15 mA | 60 mA |
| IMU ısıtıcı | 0 | 300 mA |
| **Kart toplamı** | **≈ 360 mA (1,8 W)** | **≈ 1,0 A** |
| Harici çevre birimleri | — | 2× 3 A (anahtar sınırı) |

## 3.3 Koruma

- Her güç girişinde ters polarite ve aşırı gerilim koruması (LTC4417 ve TVS).
- USB-C üzerinde ESD diyotları (TPD4E05U06).
- Tüm harici sinyallerde seri 22–100 Ω dirençler ve ESD dizileri.
- CAN hatlarında 120 Ω sonlandırma (lehim köprüsüyle seçilebilir) ve ortak mod bobini.
- Brown-out: STM32 BOR seviye 3 (2,7 V). Ayrıca TPS3808 harici reset denetleyicisi kullanılır.
