# 1. Özellikler ve Cube Orange+ Karşılaştırması

TULPAR H7, Cube Orange+'ın sunduğu her şeyi karşılayan ve aşağıdaki alanlarda onu aşan, ArduPilot/PX4 uyumlu bir uçuş kontrol kartıdır.

## 1.1 Karşılaştırma tablosu

| Özellik | Cube Orange+ | **TULPAR H7** | Fark |
|---|---|---|---|
| Ana işlemci | STM32H757 (M7 @ 400 MHz) | **STM32H753IIK6 (M7 @ 480 MHz)**, donanım AES/HASH | +%20 saat, kripto hızlandırıcı |
| Flash / RAM | 2 MB / 1 MB | 2 MB / 1 MB | eşit |
| IO işlemci | STM32F103 | STM32F103 (8 MHz kristal, datasheet içinde) | eşit, kristal spesifikasyon içinde |
| IMU sayısı | 3 | **3, üç farklı model, üç ayrı SPI hattı, üç ayrı LDO** | ortak arıza modu yok |
| IMU modelleri | ICM-45686, ICM-42688-P ×2 | **ICM-45686 + ICM-42688-P + BMI088** | BMI088 titreşime çok dayanıklı |
| Barometre | 2× MS5611 (aynı model) | **ICP-20100 + BMP581** (farklı üretici, farklı I²C hattı) | ±0,5 Pa gürültü, ortak arıza yok |
| Dahili pusula | AK09916 | **RM3100** (manyeto-endüktif, 13 nT çözünürlük) | çok daha az gürültü |
| IMU ısıtıcı / izolasyon | Var | Var (45 °C PID, sönümlü alt kart) | eşit |
| PWM çıkış | 14 (8 MAIN + 6 AUX) | **16** (8 IO + 8 FMU) | +2 |
| Çift yönlü DShot | FMU kanalları | FMU 1-6 + IO 1-8 | daha fazla RPM telemetrisi |
| Seri port (UART) | 6 | **8** (3'ü RTS/CTS akış kontrollü) + debug | +2 |
| CAN | 2 | 2 × CAN FD (TCAN1044V, 5 Mbit/s) | FD destekli transceiver |
| Ethernet | Yok | **100BASE-TX (LAN8742A)** | companion bilgisayar / ağ |
| USB | 1 | 1 (USB-C) + ikinci sanal port (SLCAN/MAVLink) | |
| Güç girişi | 2 + USB | **3 + USB**, LTC4417 öncelikli ideal-diyot | +1 yedek |
| Güç ölçümü | Analog | **Dijital INA228** (20 bit, 85 V) | çok daha hassas |
| Parametre deposu | FRAM | FRAM 32 KB | eşit |
| Log | microSD | microSD (SDMMC 4-bit) | eşit |
| Güvenlik / kimlik | — | **ATECC608B** güvenli eleman (opsiyonel) | imzalı firmware / Remote ID |
| Sensör raylarını yeniden başlatma | Kısmi | **4 bağımsız LDO, yazılımla kapat/aç** | takılan sensör kurtarılabilir |
| Bootloader | DFU + USB | DFU + USB + TELEM + **SD karttan yükleme** | sahada güncelleme |

## 1.2 Elektriksel özellikler (hedef)

| Parametre | Değer |
|---|---|
| Güç girişi (POWER1/2/3) | 4,75 – 5,7 V (güç modülünden) |
| Doğrudan batarya girişi (POWER3, yedek) | 2S – 14S (7 – 60 V), 5,3 V / 1 A buck |
| USB girişi | 5 V, yalnızca masa testi |
| Servo rayı | 0 – 10,5 V (izlenir, karttan beslenmez) |
| Toplam 5 V çıkış (HIPOWER) | 3 A, akım sınırlı (AP22814B), aşırı akım bayrağı |
| Çevre birimi 5 V (PERIPH) | 3 A, akım sınırlı (AP22814B) |
| Tipik tüketim | ~1,8 W (ısıtıcı kapalı), ~3 W (ısıtıcı açık, -20 °C) |
| Çalışma sıcaklığı | -40 … +85 °C |
| Ağırlık (hedef) | Çekirdek 38 g, taşıyıcı ile 95 g |
| Boyut (hedef) | Çekirdek 44 × 44 × 18 mm, taşıyıcı 94 × 46 mm |

## 1.3 Yazılım desteği

- **ArduPilot**: `firmware/ardupilot/TulparH7/hwdef.dat` (ArduPilot'un kendi hwdef işlemcisiyle doğrulandı, bkz. `tools/validate_hwdef.sh`).
- **PX4**: pin haritası FMUv6X ile uyumlu olduğundan `px4_fmu-v6x` hedefi temel alınarak port edilebilir (sensör listesi `boards/px4/fmu-v6x/init/rc.board_sensors` içinde değiştirilmeli).
