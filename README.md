# TULPAR H7 — Uçuş Kontrol Kartı

ArduPilot ve PX4 uyumlu, **Pixhawk Cube Orange+ özelliklerinin tamamını karşılayan ve birçok alanda aşan** açık tasarımlı bir uçuş kontrol kartı.

## Öne çıkanlar

- **STM32H753 @ 480 MHz** ana işlemci (AES/HASH hızlandırıcılı) + **STM32F103** bağımsız IO/failsafe işlemcisi
- **3 farklı model IMU** (ICM-45686, ICM-42688-P, BMI088). Her biri ayrı SPI hattında ve ayrı LDO'dan beslenir. Isıtmalı (45 °C) ve titreşim izolasyonlu alt karttadır.
- **2 farklı üreticiden barometre** (ICP-20100 + BMP581), farklı I²C hatlarında
- **RM3100** düşük gürültülü dahili pusula (PNI MagI2C + 3 bobin, kart üzerinde)
- **16 PWM çıkışı** (14 kanalda çift yönlü DShot)
- **8 UART**, **2× CAN FD**, **100 Mbit Ethernet**, USB-C, microSD, 32 KB FRAM
- **3 güç girişi + USB**, öncelikli ideal-diyot ve 20 bit dijital güç ölçümü (INA228)
- 4 bağımsız sensör güç rayı (yazılımla yeniden başlatılabilir), güvenli eleman (ATECC608B)
- Modüler yapı: çekirdek modül + araca özel taşıyıcı kart

Ayrıntılı karşılaştırma için: [docs/01-ozellikler.md](docs/01-ozellikler.md)

## Depo yapısı

| Yol | İçerik |
|---|---|
| [docs/01-ozellikler.md](docs/01-ozellikler.md) | Özellikler, Cube Orange+ karşılaştırması |
| [docs/02-mimari.md](docs/02-mimari.md) | Blok diyagramı, veri yolu tahsisi |
| [docs/03-guc-mimarisi.md](docs/03-guc-mimarisi.md) | Güç ağacı, bütçe, koruma |
| [docs/04-pin-haritasi.md](docs/04-pin-haritasi.md) | STM32H753 pin haritası (hwdef'ten otomatik) |
| [docs/05-konnektorler.md](docs/05-konnektorler.md) | Konnektör pinleri, IO MCU |
| [docs/06-pcb-ve-mekanik.md](docs/06-pcb-ve-mekanik.md) | Katman yapısı, yerleşim kuralları, kasa |
| [docs/07-test-ve-dogrulama.md](docs/07-test-ve-dogrulama.md) | Test planı |
| [docs/08-sematik.md](docs/08-sematik.md) | Şematik: sayfalar, denetim, doğrulama listesi |
| [docs/09-pcb.md](docs/09-pcb.md) | PCB: katmanlar, yerleşim, yol çizimi, DRC, üretim dosyaları, 3D |
| [docs/10-firmware.md](docs/10-firmware.md) | Hazır ArduPilot ikilileri, ilk yükleme, varsayılan parametreler |
| [hardware/tulpar_sematik.pdf](hardware/tulpar_sematik.pdf) | Şematik PDF (7 sayfa) |
| [hardware/kicad/](hardware/kicad/) | KiCad 7 projesi (`tulpar.kicad_pro`), şematikten BOM |
| [hardware/schgen/](hardware/schgen/) | Şematik üreteci (`gen.py`) ve denetleyici (`check.py`) |
| [hardware/pcbgen/](hardware/pcbgen/) | PCB üreteci, yol aktarımı, üretim ve 3D betikleri |
| [hardware/fab/](hardware/fab/) | Gerber, delik, dizgi (pick&place), montaj BOM'u (`tulpar_bom_montaj.csv`) |
| [hardware/URETIM_NOTLARI.md](hardware/URETIM_NOTLARI.md) | PCB üreticisi ve dizgi firması için sipariş/montaj notları |
| [hardware/3d/](hardware/3d/) | Tarayıcıda açılan 3D kart görüntüleyici |
| [hardware/bom.csv](hardware/bom.csv) | Özet malzeme listesi (ana parçalar) |
| [firmware/ardupilot/TulparH7/](firmware/ardupilot/TulparH7/) | ArduPilot `hwdef.dat`, `hwdef-bl.dat`, `defaults.parm`, hazır ikililer (`bin/`) |
| [tools/](tools/) | Doğrulama ve pin haritası üretme betikleri |

## ArduPilot ile derleme

Hazır ikililer `firmware/ardupilot/TulparH7/bin/` altında ([docs/10-firmware.md](docs/10-firmware.md)). Yeniden derlemek için tek komut:

```bash
tools/build_firmware.sh            # ArduPilot'u indirir, bootloader + copter/plane/rover/sub derler
```

Elle derleme:

```bash
git clone --recursive https://github.com/ArduPilot/ardupilot.git
cp -r firmware/ardupilot/TulparH7 ardupilot/libraries/AP_HAL_ChibiOS/hwdef/
cd ardupilot
Tools/scripts/build_bootloaders.py TulparH7
./waf configure --board TulparH7
./waf copter        # veya plane, rover, sub
```

Kart tanımını derlemeden doğrulamak için:

```bash
tools/validate_hwdef.sh            # ArduPilot'un gerekli kısmını geçici olarak indirir
python3 tools/gen_pinmap.py        # hwdef değişince pin haritası dokümanını yeniler
```

Testler (KiCad 7 gerekir; SITL için ArduPilot kaynak ağacı):

```bash
tools/run_tests.sh                 # şematik, PCB/DRC, SI, üretim dosyaları, 3D, firmware ikilileri
tools/run_tests.sh ~/ardupilot      # + SITL'de varsayılan parametreler, arm, 10 m kalkış, iniş
```

## Durum

| Bileşen | Durum |
|---|---|
| Gereksinimler ve mimari | ✅ Tamamlandı |
| ArduPilot hwdef (uygulama + bootloader) | ✅ ArduPilot hwdef işlemcisiyle doğrulandı |
| Pin haritası, güç ağacı, BOM | ✅ Tamamlandı |
| Şematik (KiCad 7, 6 sayfa, 318 bileşen) | ✅ Elektriksel denetimden geçti. Sensör pinleri datasheet'lerle doğrulandı; ICM-45686 ve HX1188NL açık ([8.4](docs/08-sematik.md#84-üretim-öncesi-doğrulama-listesi)) |
| PCB yerleşimi (116×86 mm, 8 katman) | ✅ [docs/09-pcb.md](docs/09-pcb.md) |
| PCB yol çizimi | ✅ 0 bağlanmamış, 0 DRC hatası; USB/CAN/ETH/RMII/SDMMC uzunluk denetimi geçti ([9.5](docs/09-pcb.md#95-yol-çizimi)) |
| Üretim dosyaları (Gerber, delik, dizgi, montaj BOM'u) | ✅ [hardware/fab/](hardware/fab/) + [üretim notları](hardware/URETIM_NOTLARI.md); siparişte empedans ve 0,15 mm delik üreticiyle teyit edilmeli |
| 3D görünüm | ✅ [hardware/3d/](hardware/3d/) |
| Varsayılan ArduPilot yazılımı | ✅ Copter/Plane/Rover/Sub + bootloader, [docs/10-firmware.md](docs/10-firmware.md) |
| Otomatik testler | ✅ `tools/run_tests.sh`: 25 tasarım/üretim/firmware testi, SI raporu, ArduPilot SITL kalkış-iniş |
| Prototip üretimi ve donanım testi | ⏳ Kart üretilince [docs/07](docs/07-test-ve-dogrulama.md) planıyla |

> **Not:** `APJ_BOARD_ID 7300` yerel geliştirme içindir. Resmi ArduPilot dağıtımı için ArduPilot geliştiricilerinden bir kart kimliği alınmalıdır.
