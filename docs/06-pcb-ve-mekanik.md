# 6. PCB ve Mekanik Tasarım

## 6.1 Modüler yapı

TULPAR, Cube'daki gibi **çekirdek modül + taşıyıcı kart** olarak tasarlanmıştır.

- **Çekirdek (44 × 44 mm):** FMU, IO MCU, sensörler, FRAM, microSD, LDO'lar. Alüminyum kasa içindedir ve sönümleyici köpükle taşıyıcıdan ayrılır.
- **IMU alt kartı (22 × 22 mm):** 3 IMU ve ısıtıcı. Çekirdeğe esnek-sert (rigid-flex) bağlantıyla takılır. Silikon sönümleyicilerle (Shore 30A) izole edilir.
- **Taşıyıcı (94 × 46 mm):** Konnektörler, güç girişi, buck dönüştürücü, CAN/Ethernet PHY. Farklı araçlar (multikopter, VTOL, rover, deniz) için farklı taşıyıcılar üretilebilir.
- **Kart-kart bağlantısı:** 2× Hirose DF40C-100DS (100 pin, 0,4 mm adım).

## 6.2 Katman yapısı (çekirdek, 8 katman, 1,6 mm, FR-4 Tg170)

| Katman | Kullanım |
|---|---|
| L1 | Bileşenler, yüksek hızlı sinyaller (SDMMC, RMII) |
| L2 | Kesintisiz GND |
| L3 | Sinyal (SPI, I²C) |
| L4 | 3V3 güç bölgeleri (FMU / SENS1-4 ayrı adalar) |
| L5 | 5V / VBAT |
| L6 | Sinyal (UART, PWM) |
| L7 | Kesintisiz GND |
| L8 | Bileşenler (alt), FRAM, LDO'lar |

UFBGA176 için 0,65 mm adım uygundur. Via-in-pad gerektirmez: 0,2 mm via ve 0,1 mm iz/aralık kullanılır (sınıf 3 üretici).

## 6.3 Yerleşim kuralları

1. **Pusula (RM3100)** ısıtıcıdan, güç bobinlerinden ve yüksek akım izlerinden en az 15 mm uzakta olmalıdır. Isıtıcı akımı bükümlü çift olarak geri dönmelidir.
2. **Barometreler** açık hücreli köpükle kapatılır. Işığa ve hava akımına karşı korunur. ICP-20100 ile BMP581 kartın zıt köşelerine yerleştirilir.
3. **IMU'lar** alt kartın ağırlık merkezine yakın, eksenleri hizalı olarak yerleştirilir. Her birinin altı GND ile doldurulur, 3V3 adası ayrıdır.
4. **16 MHz kristal** FMU'ya 5 mm'den yakın konur ve GND halkasıyla çevrilir.
5. **RMII izleri** 50 Ω tek uçlu olmalı, uzunlukları ±2 mm içinde eşlenmelidir. REF_CLK izi en kısa tutulur.
6. **USB D+/D-** 90 Ω diferansiyel olarak çekilir.
7. **CAN_H/CAN_L** 120 Ω diferansiyel olarak çekilir. Transceiver konnektöre yakın konur.
8. Tüm harici konnektör pinlerinde ESD diyotu konnektörün hemen arkasına yerleştirilir.

## 6.4 Kasa

- CNC alüminyum 6061-T6 çekirdek kasa, eloksal. Aynı zamanda EMI kalkanıdır.
- Taşıyıcı kapağı PA12-CF (SLS) malzemedendir.
- Montaj: 4× M3, 30,5 mm ve 45 mm delik desenleri.
