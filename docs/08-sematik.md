# 8. Şematik (KiCad 7)

Şematik **kod olarak** tutulur: `hardware/schgen/gen.py` KiCad 7 şema dosyalarını üretir. FMU'nun 118 pininin bağlantısı doğrudan `firmware/ardupilot/TulparH7/hwdef.dat` dosyasından okunur. Bu sayede firmware ile donanım birbirinden ayrışamaz: hwdef'te bir pin değişirse şema da değişir.

## 8.1 Sayfalar

| Sayfa | Dosya | İçerik |
|---|---|---|
| 1 | `tulpar.kicad_sch` | Kök sayfa (hiyerarşi) |
| 2 | `fmu.kicad_sch` | STM32H753IIK6, dekuplaj, 16 MHz kristal, RGB LED, FRAM, HW sürüm bölücüleri |
| 3 | `sensors.kicad_sch` | ICM-45686, ICM-42688-P, BMI088, ICP-20100, BMP581, RM3100, ATECC608B, IMU ısıtıcı |
| 4 | `power.kicad_sch` | LTC4417 (3 giriş), LMR36510 buck, 5 LDO, SD/DSM yük anahtarları, AP22814B 5 V rayları, TPS3808 |
| 5 | `iomcu.kicad_sch` | STM32F103C8T6, 8 MHz kristal, PWM seri dirençleri, VSERVO/RSSI bölücüleri, RC giriş |
| 6 | `interfaces.kicad_sch` | LAN8742A + manyetik, 2× CAN FD, USB-C, microSD |
| 7 | `connectors.kicad_sch` | Tüm JST-GH konnektörler, ESD dizileri, servo başlıkları, buzzer |

PDF çıktısı: [`hardware/tulpar_sematik.pdf`](../hardware/tulpar_sematik.pdf)

**Özet:** 318 bileşen, 111 BOM kalemi, 257 bağlı ağ, 147 sayfalar arası ağ.

## 8.2 Çizim biçimi

Her bileşenin her pininden kısa bir tel çıkar ve ucuna ağ adı etiketi konur. Birden fazla sayfada geçen ağlar global etiket olur. Bağlanmayan pinler NC (✕) ile işaretlenir. Bu "etiketli netlist" biçimi incelemesi ve otomatik denetimi kolaydır. PCB'ye aktarıldıktan sonra yerleşim KiCad PCB editöründe yapılır.

## 8.3 Yeniden üretme ve denetim

Gereksinimler: KiCad 7 (`kicad-cli`) ve resmi sembol kütüphanesi (`/usr/share/kicad/symbols`).

```bash
python3 hardware/schgen/gen.py     # şemayı, BOM'u ve pin raporunu üretir
python3 hardware/schgen/check.py   # elektriksel denetim (aşağıda)
kicad-cli sch export pdf -o hardware/tulpar_sematik.pdf hardware/kicad/tulpar.kicad_sch
```

KiCad 7 komut satırında ERC olmadığı için `check.py`, `kicad-cli` ile netlist dışa aktarır ve şunları denetler:

1. **Sarkan ağ:** Tek uçlu ağlara yalnızca NC işaretli pinlerde izin verilir.
2. **Sürücü:** `power_in` pini olan her ağda bir `power_out` veya PWR_FLAG bulunmalıdır.
3. **Çıkış çakışması:** Bir ağda birden fazla itme-çekme çıkış olmamalıdır.
4. **Sürülmeyen giriş:** Yalnızca girişlerden oluşan bir ağ olmamalıdır.
5. **hwdef uyumu:** FMU'nun her pini hwdef.dat'taki işlevle aynı ağa bağlı olmalıdır (118/118).

Güncel sonuç: **hatasız**. Denetleyici, kasıtlı olarak bozulmuş bir kopya üzerinde sarkan ağları ve hwdef uyuşmazlıklarını yakaladı.

Üretilen yardımcı dosyalar:
- `hardware/kicad/bom_sematik.csv`: şematikten gruplanmış tam malzeme listesi
- `hardware/kicad/pin_report.csv`: her pinin bağlı olduğu ağ (1269 satır)
- `hardware/kicad/tulpar.kicad_sym`: özel semboller

## 8.4 Üretim öncesi doğrulama listesi

Pin numaraları ve topları KiCad resmi kütüphanesinden gelen parçalar (STM32H753IIKx, STM32F103C8Tx, LAN8742A, LTC4417, LMR36510, TLV757, AP22814B, TPS3808, ATECC608B, TJA1051T/3 ≡ TCAN1044V, USB-C, microSD) güvenilirdir.

Özel semboller üretici belgeleriyle şöyle karşılaştırıldı:

| Parça | Kaynak | Sonuç |
|---|---|---|
| BMI088 | KiCad resmi BMI088 sembolü ve ayak izi | **Düzeltildi:** pin 2 NC değil GNDA (GND'ye bağlandı). Ayak izi yanlıştı (6+2 pad, ters numaralama); resmi `Bosch_LGA-16_4.5x3mm…ClockwisePinNumbering` ile değiştirildi |
| ICM-42688-P | KiCad resmi IIM-42652 sembolü (aynı kalıp, DS-000440) | Pinler aynı. **Düzeltildi:** pin 7 GND'ye bağlandı |
| BMP581 | BST-BMP581-DS004 tablo 28, şekil 30, bölüm 8.2 | **Düzeltildi:** pin 1 VDDIO / pin 2 SCK terslenmişti. Ayak izi datasheet'e göre yeniden çizildi (3-2-3-2 düzen, ped 0,25×0,275 + 25 µm). Adres 0x46 (SDO = GND) hwdef ile uyumlu |
| ICP-20100 | DS-000416 tablo 18, şekil 9 ve 19 | **Düzeltildi:** pin dizilimi tümüyle farklıydı (1 CSB, 2 SCL, 3 VSS, 4 SDA, 5 VDD, 6 SDO/AD0, 7 INT, 8-9 RESV→GND, 10 VDDIO). Ayak izi yeniden çizildi. AD0 VDDIO'ya alındı: adres 0x64 (hwdef ile uyumlu; önceki şemada 0x63 olurdu) |
| RM3100 | PNI RM3100 kılavuzu Doc 1017252 r06 | **Yeniden tasarlandı:** yer tutucu "modül" kaldırıldı. MagI2C ASIC (MLF-28) + 2× Sen-XY-f + Sen-Z-f, 6× 121 Ω bias direnci, 33 kΩ REXT, 10 µF + 100 nF (şekil 4-2). Bobin yönleri şekil 4-4 NED düzenine göre (X ileri = kart +x). Ayak izleri şekil 3-3, 3-6, 3-7'den. Adres 0x20 |
| TPS22918 | KiCad resmi TPS22917DBV sembolü (aynı DBV pin dizilimi) | Pinler aynı |
| LTC4417, LAN8742A, STM32H753 | Resmi semboller | Pinler doğru. Devre değerleri (EN/HYS, 49,9 Ω, VCAP) uygulama notlarıyla gözden geçirilmeli |
| ICM-45686 | ICM-45686 datasheet DS-000489 r1.1 (tablo 10, şekil 4, bölüm 10.2) | **Eşleşti:** 14 pinin tümü doğru; RESV (2, 3, 7, 10, 11) boşta bırakılabilir. LGA-14 ped merkezleri ±1,1625 / ±0,9125 mm datasheet'le aynı. VDD/VDDIO 100 nF (datasheet tablo 11) mevcut |
| HX1188NL | Pulse HX1188NL datasheet rev H (PS-2005.001-G) | **Pinler eşleşti** (1 TD+, 2 TCT, 3 TD−, 6 RD+, 7 RCT, 8 RD−, 9 RX−, 10 CMT, 11 RX+, 14 TX−, 15 CMT, 16 TX+; 4, 5, 12, 13 bağlantısız). **Ayak izi düzeltildi:** genel SOIC-16W (10,3 mm gövde, ped 0,6×2,05) yerine datasheet kara deseni (ped 0,76×1,65, merkez ±4,255) ve gerçek 12,7 mm gövde. Eski ayak izinde gövde C83 ile çakışıyordu; C83 kaydırıldı |

Notlar:
- RM3100 Z bobininin kutup işareti, 1. pedin (ZDRVN düğümü) yanındadır. Ters
  takılırsa Z ekseni aynalanır ve bu yazılımla düzeltilemez. Dizgi sonrası
  görsel kontrol listesinde yer almalıdır.
- IMU ve pusula eksenlerinin kart eksenine göre yönü (hwdef `ROTATION_*`) ilk
  çalıştırmada ArduPilot'un ivmeölçer ve pusula kalibrasyonuyla doğrulanmalıdır
  ([7. bölüm](07-test-ve-dogrulama.md)).

## 8.5 Sıradaki adım: PCB

1. KiCad'de `tulpar.kicad_pro` açılır, *Tools → Update PCB from Schematic* ile bileşenler PCB'ye aktarılır.
2. Özel footprint'ler çizilir: ICP-20100, RM3100, IMU alt kartı ve rigid-flex bağlantısı.
3. Yerleşim ve kurallar `docs/06-pcb-ve-mekanik.md`'deki gibidir: 8 katman, UFBGA176 kaçış yolları, RMII/USB/CAN empedans kontrolü.
