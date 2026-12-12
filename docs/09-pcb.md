# 9. PCB Tasarımı

Bu bölüm TULPAR H7'nin ilk prototip PCB'sini anlatır: kart yapısı, yerleşim,
yol çizimi, tasarım kuralı denetimi (DRC), üretim dosyaları ve 3D görünüm.
Kart, şematikle aynı kaynaktan ([hardware/schgen/](../hardware/schgen/))
betiklerle üretilir. Elle çizilmiş tek bir öğe yoktur. Böylece şematik
değişince kart da yeniden üretilebilir.

![3D görünüm](img/tulpar_3d_iso.png)

## 9.1 Prototip kartı ile hedef mimari arasındaki fark

[6. bölüm](06-pcb-ve-mekanik.md) uçuş kartının nihai hâlini çekirdek modül +
IMU alt kartı + taşıyıcı olarak tanımlar. İlk prototip bilerek **tek parça**
yapılmıştır:

| | Hedef (bölüm 6) | Prototip (bu bölüm) |
|---|---|---|
| Yapı | Çekirdek 44×44 + taşıyıcı 94×46 mm, DF40 kart-kart | Tek kart **116 × 86 mm** |
| Katman | 8 (çekirdek) | **6** |
| IMU izolasyonu | Rigid-flex alt kart, silikon sönümleyici | Aynı kart üzerinde, IMU bölgesi ayrı 3V3 adalarıyla |
| Amaç | Uçuş | Elektriksel doğrulama, firmware geliştirme, sensör karakterizasyonu |

Tek kart; devre doğrulanana kadar konnektör ve rigid-flex maliyetinden kaçınır.
Ayrıca her ağa test için doğrudan erişim sağlar. Şematik iki yapıda da aynıdır.

## 9.2 Katman yapısı (6 katman, 1,6 mm)

| Katman | KiCad adı | Kullanım |
|---|---|---|
| L1 | F.Cu | Bileşenler, sinyal, GND dökümü |
| L2 | In1.Cu (**GND**) | Kesintisiz GND düzlemi |
| L3 | In2.Cu | Sinyal |
| L4 | In3.Cu | Sinyal |
| L5 | In4.Cu (**GND2**) | Kesintisiz GND düzlemi |
| L6 | B.Cu | Sinyal, GND dökümü |

İç sinyal katmanlarının her biri bir GND düzlemine komşudur (L3–L2, L4–L5).
Dış katmanlardaki GND dökümleri, iç düzlemlere yaklaşık 2 mm ızgarada **GND
dikiş vialarıyla** bağlanır. Bu, kopuk bakır adası bırakmaz ve EMI'yi azaltır.

## 9.3 Tasarım kuralları ve ağ sınıfları

| Sınıf | İz | Aralık | Via | Ağlar |
|---|---|---|---|---|
| Default | 0,10 mm | 0,10 mm | 0,4 / 0,2 mm | Tüm sinyaller |
| Ray | 0,25 mm | 0,10 mm | 0,45 / 0,2 mm | GND, tüm +3V3_*, FMU_VCAP_* |
| Guc | 0,40 mm | 0,15 mm | 0,6 / 0,3 mm | VDD_5V_IN, VDD_BRICK1-3, VBAT3, USB_VBUS, +5V_HIPOWER, +5V_PERIPH, VSERVO, BUCK_SW, HEATER_D, LT_VS1-3 |

- Kenar–bakır mesafesi 0,3 mm, delik aralığı 0,2 mm, en küçük halka 0,1 mm.
- Bu değerler yaygın 6 katman süreçlerinin sınırları içindedir (0,1/0,1 mm iz/aralık, 0,2 mm via deliği); sipariş öncesi üreticinin kurallarıyla karşılaştırın.
- Ray sınıfının aralığı 0,1 mm'dir. 0,65 mm adımlı BGA'da 0,12 mm aralıkla pedler arasına via sığmaz.

## 9.4 Yerleşim

Yerleşim [hardware/pcbgen/build_pcb.py](../hardware/pcbgen/build_pcb.py)
içindeki kat planıyla yapılır.

![Üst taraf](img/tulpar_3d_top.png)

Bölüm 6.3 kurallarının denetimi:

| Kural | Sonuç |
|---|---|
| Pusula (U8, RM3100) ısıtıcıdan ≥ 15 mm | Isıtıcı MOSFET'ine ≈ 39 mm ✅ |
| Pusula güç bobininden (L1) uzak | ≈ 42 mm ✅ |
| Barometreler zıt bölgelerde | ICP-20100 ile BMP581 arası ≈ 44,6 mm ✅ |
| 16 MHz kristal FMU'ya < 5 mm | Y1, OSC_IN bilyesine 4,9 mm ✅ |
| 4 × M3 montaj deliği, köşelerden 4 mm | ✅ |

## 9.5 Yol çizimi

Yollar [Freerouting](https://github.com/freerouting/freerouting) 1.9 ile
otomatik çizilir. Akış şöyledir:

1. `fanout_bga.py`, FMU BGA'sının (UFBGA176, 0,65 mm) iç pedlerine ve tüm
   GND/3V3 pedlerine dogbone çıkış viası koyar. Bu çıkışları sabitler ve
   Specctra DSN dosyasını yazar. Yol bulucu yoğun BGA'dan kendi başına çıkmakta zorlanır.
2. Freerouting DSN'i çizer ve `.ses` oturum dosyasını yazar.
3. `finish_pcb.py` adımları:
   - oturumu karta işler,
   - dış katman GND dökümlerini ekler,
   - dikiş vialarını yerleştirir,
   - zonları doldurur,
   - DRC raporunu [hardware/kicad/drc_report.txt](../hardware/kicad/drc_report.txt) dosyasına yazar.

![Yollar (dış dökümler gizli)](img/tulpar_yollar.png)

Renkler: kırmızı F.Cu, turkuaz In2, turuncu In3, mavi B.Cu.

### Sonuç

__ROUTING_RESULT__

### Üretimden önce elle yapılması gerekenler

Otomatik yol bulucu bağlantıyı sağlar ama aşağıdaki **sinyal bütünlüğü**
kurallarını uygulamaz. Bu hatlar KiCad'de elle yeniden çizilmelidir:

1. **USB D+/D−**: 90 Ω diferansiyel çift, eşit uzunluk, katman geçişsiz.
2. **CAN1/CAN2 H-L**: 120 Ω diferansiyel çift.
3. **RMII (Ethernet)**: 50 Ω, uzunluk eşleme ±2 mm, REF_CLK en kısa.
4. **SDMMC**: uzunluk eşleme ±2 mm.
5. **Isıtıcı akımı**: gidiş ve dönüş yan yana (bölüm 6.3/1).
6. Empedans için üreticinin katman yapısıyla iz genişliklerini hesaplayın.
   1,6 mm 6 katmanda L1–L2 için 50 Ω ≈ 0,2 mm'dir; üretici değerini kullanın.
7. Kalan bağlanmamış uçları (varsa) tamamlayın ve DRC'nin sıfır hata verdiğini doğrulayın.

## 9.6 DRC durumu

| Tür | Adet | Not |
|---|---|---|
__DRC_TABLE__

## 9.7 Üretim dosyaları

[hardware/fab/](../hardware/fab/):

| Dosya | İçerik |
|---|---|
| `tulpar_gerber.zip` | Üreticiye gönderilecek paket: 6 bakır katmanı, maske, pasta, serigraf, kenar, Excellon delikleri |
| `gerber/` | Aynı dosyaların açık hâli, delik haritası PDF'leri ve `gbrjob` |
| `tulpar_pos.csv` | Dizgi (pick&place) dosyası, iki taraf |
| `pdf_*.pdf` | Katman başına inceleme PDF'i |

Malzeme listesi şematikten üretilir: [hardware/kicad/](../hardware/kicad/).

## 9.8 3D görünüm

- Görüntüleyici: [hardware/3d/index.html](../hardware/3d/index.html). three.js depoda
  olduğu için internet gerekmez:

  ```bash
  cd hardware/3d && python3 -m http.server 8000
  # tarayıcı: http://localhost:8000
  ```

  Fareyle döndürün, tekerlekle yakınlaştırın. Düğmeler: İzometrik / Üst / Alt / Bileşenler.
- Model, KiCad'in STEP çıktısından üretilen `tulpar.glb` dosyasıdır. Bakır, maske ve
  serigraf görünümü gerçek katmanlardan alınan dokularla (`top.png`, `bottom.png`) verilir.
- RM3100, güç bobini L1 ve buzzer için KiCad kütüphanesinde 3D model yoktur.
  Bunlar yalnızca ayak izi olarak görünür.
- Tam mekanik model için KiCad'de **Dosya → Dışa Aktar → STEP** kullanılabilir.

## 9.9 Yeniden üretme

```bash
cd hardware/pcbgen
python3 build_pcb.py                   # şematikten yerleşim, kurallar, iç GND düzlemleri
python3 fanout_bga.py /tmp/tulpar.dsn  # BGA çıkışları + Specctra DSN
xvfb-run -a java -jar freerouting-1.9.0.jar -de /tmp/tulpar.dsn -do /tmp/tulpar.ses -mp 10 -mt 1
python3 finish_pcb.py /tmp/tulpar.ses  # yolları işle, GND dökümü + dikiş, DRC raporu
./export_fab.sh                        # Gerber, delik, dizgi, PDF
OCC_PYTHON=<cadquery-ocp kurulu python> python3 make_3d.py   # GLB + dokular
node render_3d.js ../3d ../../docs/img # 3D ekran görüntüleri (Playwright)
./copper_png.sh                        # yol görselleri
```

Notlar:
- `-mt 1` önemlidir. Freerouting'in çok iş parçacıklı optimizasyonu aralık ihlali üretebilir.
- Freerouting ekransız sunucuda `xvfb-run` ister.
