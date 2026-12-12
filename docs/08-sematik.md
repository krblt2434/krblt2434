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

**Özet:** 308 bileşen, 107 BOM kalemi, 244 bağlı ağ, 147 sayfalar arası ağ.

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

Aşağıdaki maddeler ise **PCB siparişinden önce üretici datasheet'i ile mutlaka karşılaştırılmalıdır**:

| Parça / devre | Doğrulanacak |
|---|---|
| ICM-45686 | Özel sembol. Pin numaraları ICM-42688-P yerleşimi varsayılarak girildi (DS-000577). |
| ICM-42688-P | Özel sembol. RESV pinlerinin GND/NC durumu (DS-000347). |
| BMI088 | Özel sembol. Pin tablosu (BST-BMI088-DS001 bölüm 7). |
| ICP-20100 | Özel sembol. Pin numaraları doğrulanmadı; footprint özel çizilmeli (DS-000186). |
| BMP581 | Özel sembol. BMP390 yerleşimi varsayıldı (BST-BMP581-DS004). |
| RM3100 | Mantıksal blok. PNI entegrasyon kılavuzundaki ASIC + 3 bobin şemasıyla açılmalı. |
| TPS22918 | Özel sembol. Pin tablosu (SLVSD76). |
| HX1188NL | Özel sembol. Pin numaraları ve PHY tarafı orta uç bağlantısı. |
| LTC4417 | EN, ~SHDN, CAS ve HYS bağlantıları datasheet'teki "Typical Application" ile karşılaştırılmalı. |
| LAN8742A | TX/RX hatlarındaki 49,9 Ω çekme dirençleri ve orta uç beslemesi (AN8.13 referans tasarımı). |
| LTC4417 yolları | AO3401A (SOT-23, 4 A) kanal başına ~2 A'ya uygundur. Daha yüksek akım için PowerPAK P-MOSFET seçilmeli. |
| STM32H753 | VCAP kondansatörleri ve SMPS/LDO besleme modu (H753'te yalnızca LDO) AN5419 ile kontrol edilmeli. |

## 8.5 Sıradaki adım: PCB

1. KiCad'de `tulpar.kicad_pro` açılır, *Tools → Update PCB from Schematic* ile bileşenler PCB'ye aktarılır.
2. Özel footprint'ler çizilir: ICP-20100, RM3100, IMU alt kartı ve rigid-flex bağlantısı.
3. Yerleşim ve kurallar `docs/06-pcb-ve-mekanik.md`'deki gibidir: 8 katman, UFBGA176 kaçış yolları, RMII/USB/CAN empedans kontrolü.
