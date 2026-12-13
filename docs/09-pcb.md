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
| Katman | 8 (çekirdek) | **8** |
| IMU izolasyonu | Rigid-flex alt kart, silikon sönümleyici | Aynı kart üzerinde, IMU bölgesi ayrı 3V3 adalarıyla |
| Amaç | Uçuş | Elektriksel doğrulama, firmware geliştirme, sensör karakterizasyonu |

Tek kart; devre doğrulanana kadar konnektör ve rigid-flex maliyetinden kaçınır.
Ayrıca her ağa test için doğrudan erişim sağlar. Şematik iki yapıda da aynıdır.

## 9.2 Katman yapısı (8 katman, 1,6 mm)

| Katman | KiCad adı | Kullanım |
|---|---|---|
| L1 | F.Cu | Bileşenler, sinyal, GND dökümü |
| L2 | In1.Cu (**GND**) | Kesintisiz GND düzlemi |
| L3 | In2.Cu | Sinyal (L2'ye referanslı) |
| L4 | In3.Cu | Sinyal |
| L5 | In4.Cu | Sinyal |
| L6 | In5.Cu | Sinyal (L7'ye referanslı) |
| L7 | In6.Cu (**GND2**) | Kesintisiz GND düzlemi |
| L8 | B.Cu | Sinyal, GND dökümü |

Dış katmanlardaki GND dökümleri, iç düzlemlere yaklaşık 2 mm ızgarada **GND
dikiş vialarıyla** bağlanır. Bu, kopuk bakır adası bırakmaz ve EMI'yi azaltır.
Altı katmanlı ilk denemede FMU BGA'sının çevresinde yol kanalı yetmedi (68
bağlanmamış uç kaldı). Bu yüzden kart, bölüm 6.2'deki 8 katman yapısına çıkarıldı.

## 9.3 Tasarım kuralları ve ağ sınıfları

| Sınıf | İz | Aralık | Via | Ağlar |
|---|---|---|---|---|
| Default | 0,10 mm | 0,10 mm | 0,4 / 0,2 mm | Tüm sinyaller |
| Ray | 0,25 mm | 0,10 mm | 0,45 / 0,2 mm | GND, tüm +3V3_*, FMU_VCAP_* |
| Guc | 0,40 mm | 0,15 mm | 0,6 / 0,3 mm | VDD_5V_IN, VDD_BRICK1-3, VBAT3, USB_VBUS, +5V_HIPOWER, +5V_PERIPH, VSERVO, BUCK_SW, HEATER_D, LT_VS1-3 |

- **BGA çıkış viası 0,3 / 0,15 mm** (lazer veya mekanik mikro-delik; halka 0,075 mm).
  0,4 mm via ile 0,65 mm adımda vialar arasında yalnızca 0,25 mm kalıyordu.
  Bu, 0,1 mm iz + 2 × 0,1 mm aralık için yetmez ve iç katmanlarda kanal açılmaz.
  0,3 mm via ile aralık 0,35 mm'dir, her via sırası arasından bir iz geçer.
- Kural dosyasındaki alt sınırlar: via 0,3 mm, delik 0,15 mm, halka 0,075 mm,
  delik aralığı 0,15 mm, kenar–bakır 0,3 mm.
- Delik aralığı 0,15 mm'dir. USB-C (J2) KiCad kütüphane ayak izinin kendi
  içinde 0,194 mm vardır; 0,2 mm kural bu yüzden hata veriyordu.
- 0,15 mm delik bazı ekonomik 8 katman hatlarında ek ücretlidir (HDI). Sipariş
  öncesi üreticinin kurallarıyla karşılaştırın.
- Ray sınıfının aralığı 0,1 mm'dir. 0,65 mm adımlı BGA'da daha büyük aralıkla
  pedler arasına via sığmaz.
- `FMU_VCAP_F13` bağlantısı BGA içinde 0,25 mm iz sığmadığı için 0,1 mm iz ile
  çizildi. Kondansatör düşük akımlı çekirdek regülatör dekuplajıdır; ilk prototip
  için yeterlidir, kart düzeninde kısaltılması önerilir.

## 9.4 Yerleşim

Yerleşim [hardware/pcbgen/build_pcb.py](../hardware/pcbgen/build_pcb.py)
içindeki kat planıyla yapılır.

![Üst taraf](img/tulpar_3d_top.png)

Bölüm 6.3 kurallarının denetimi. Bu kurallar `tests/test_tulpar.py` içinde de denetlenir:

| Kural | Sonuç |
|---|---|
| Pusula (U8, RM3100) ısıtıcıdan ≥ 15 mm | Isıtıcı MOSFET'ine ≈ 39 mm ✅ |
| Pusula güç bobininden (L1) uzak | ≈ 42 mm ✅ |
| Barometreler zıt bölgelerde | ICP-20100 ile BMP581 arası ≈ 44,6 mm ✅ |
| 16 MHz kristal FMU'ya < 5 mm | Y1, OSC_IN bilyesine 4,9 mm ✅ |
| 4 × M3 montaj deliği, köşelerden 4 mm | ✅ |

**Yerleşim düzeltmesi (ECO):** R96 (USB D+ seri direnci), R97'nin (D−) 8 mm
solundaydı. Bu yüzden FMU tarafında D+/D− uzunluk farkı 6,7 mm çıkıyordu.
R96, R97'nin hemen üstüne (99,95; 72,85 mm) taşındı ve iki ağ yeniden çizildi.
Fark 1,4 mm'ye indi. Taşıma `finish_pcb.py` içindeki `ECO_MOVES` tablosundadır.

## 9.5 Yol çizimi

Yol çizimi dört adımda tamamen betiklerle yapılır:

1. **`fanout_bga.py`** — FMU BGA'sının (UFBGA176, 0,65 mm) dış sıradan
   içerideki bilyelerine çeyrek yönüne doğru dogbone çıkışı (0,3/0,15 mm via)
   koyar. Kısa F.Cu iziyle her GND SMD pedinin yanına 0,45/0,2 mm GND viası
   ekler (267 adet). Bu çıkışları sabitler ve Specctra DSN dosyasını yazar.
   Çıkış halkası `TULPAR_FANOUT_RING` ile seçilir; varsayılan 1'dir.
2. **[Freerouting](https://github.com/freerouting/freerouting) 1.9** — DSN'i
   10 geçişte çizer: yol çizimi 14 dk, optimizasyon 3 dk. Kullanılan DSN ve
   oturum dosyası [hardware/kicad/routing/](../hardware/kicad/routing/) altındadır.
3. **`finish_pcb.py`** — sırasıyla:
   - oturumu karta işler ve ECO taşımalarını uygular,
   - yol bulucunun bıraktığı bağlantıları kendi A* labirent yönlendiricisiyle
     ([maze_route.py](../hardware/pcbgen/maze_route.py)) tamamlar. Bu yönlendirici
     0,05 mm ızgarada 6 sinyal katmanında çalışır. Engel aralığı iki ağ
     sınıfından büyük olanıdır. Gerekirse kilitsiz yolları söküp yeniden çizer.
     Geniş iz sığmazsa 0,1 mm iz dener.
   - gereksiz vialarla ucu boşta kalan izleri temizler,
   - uzunluk eşlemesini yapar ([tune_lengths.py](../hardware/pcbgen/tune_lengths.py)):
     kısa kalan hatta serpantin ekler ve her parçayı aralık kurallarına göre denetler,
   - dış katman GND dökümlerini ekler, dikiş vialarını yerleştirir, zonları doldurur,
   - DRC raporunu [hardware/kicad/drc_report.txt](../hardware/kicad/drc_report.txt) dosyasına yazar.
4. **`si_report.py`** — diferansiyel çift ve veri grubu uzunluklarını denetler.

![Yollar (dış dökümler gizli)](img/tulpar_yollar.png)

Katmanlar KiCad'in varsayılan katman renkleriyle çizilir (F.Cu kırmızı, iç katmanlar turkuaz, turuncu, mor ve pembe tonları). Dış GND dökümleri bu görselde gizlidir.

### Sonuç

| | Değer |
|---|---|
| Yol parçası | 4064 (toplam ≈ 10,2 m) |
| Sinyal viası | 542 (154'ü 0,3/0,15 mm BGA viası) |
| GND viası (çıkış + dikiş) | 910 |
| **Bağlanmamış uç** | **0** |
| **DRC hatası** | **0** |

Katman başına iz uzunluğu: F.Cu 2,6 m, In2 2,2 m, In3 1,9 m, In4 2,0 m,
In5 1,4 m, B.Cu 0,15 m.

| Deneme | Bağlanmamış |
|---|---|
| 6 katman, 4 / 8 geçiş | 111 / 92 |
| 6 katman, BGA çıkışı + 10 geçiş | 68 |
| 8 katman, 0,4 mm BGA viası | 41 → 36 → 15 (GND ped çıkışıyla) |
| **8 katman, 0,3 mm BGA viası + labirent tamamlama** | **0** |

### Sinyal bütünlüğü

`python3 hardware/pcbgen/si_report.py` çıktısı:

| Hat | Uzunluklar (mm) | Fark (mm) | Sınır | Sonuç |
|---|---|---|---|---|
| USB (FMU tarafı) | 9,5 / 10,9 | 1,4 | ≤ 5 | ✅ |
| USB (konnektör) | 55,0 / 57,5 | 2,5 | ≤ 5 | ✅ |
| CAN1 | 16,4 / 15,2 | 1,2 | ≤ 10 | ✅ |
| CAN2 | 28,6 / 21,3 | 7,3 | ≤ 10 | ✅ |
| ETH TX | 26,9 / 31,0 | 4,0 | ≤ 5 | ✅ |
| ETH RX | 31,7 / 34,2 | 2,5 | ≤ 5 | ✅ |
| ETH hat TX | 4,6 / 8,4 | 3,8 | ≤ 5 | ✅ |
| ETH hat RX | 11,9 / 14,9 | 3,0 | ≤ 5 | ✅ |
| RMII (7 hat) | 22,0 … 38,0 | 16,0 | ≤ 30, en uzun ≤ 100 | ✅ |
| SDMMC (6 hat) | 46,3 … 64,7 | 18,3 | ≤ 30, en uzun ≤ 100 | ✅ |

Sınırların gerekçesi:
- USB 12 Mbit/s (FS): 5 mm ≈ 30 ps kayma, bit süresi 83 ns.
- RMII 50 MHz: 30 mm ≈ 0,2 ns, kurulum/tutma payı birkaç ns.
- SDMMC 50 MHz'e kadar.
- SDMMC'de SD_CLK, seri direncin (R100) iki tarafı toplanarak ölçülür.

Otomatik akış **empedansı** denetlemez. Üretici katman yapısı belli olunca
USB (90 Ω fark), CAN (120 Ω) ve RMII (50 Ω) iz genişliklerini üreticinin
hesaplayıcısıyla doğrulayın. 1,6 mm 8 katmanda L1–L2 için 50 Ω yaklaşık
0,15–0,2 mm'dir. Ayrıca ısıtıcı akımında gidiş ve dönüşün yan yana olmasını
(bölüm 6.3/1) KiCad'de görsel olarak kontrol edin.

## 9.6 DRC durumu

| Tür | Adet | Önem | Not |
|---|---|---|---|
| Bağlanmamış, aralık, kısa devre, delik, halka, via boyutu | **0** | hata | — |
| Serigraf çakışması / bakır üstü serigraf / kenar | 95 / 65 / 2 | uyarı | Kozmetik. Üretici serigrafı pedlerden kırpar; referans yazıları elle taşınabilir |
| Yazı yüksekliği, kütüphane ayak izi farkı | 199 / 199 | uyarı | KiCad 7 kütüphanesiyle sürüm farkı, elektriksel değil |

## 9.7 Üretim dosyaları

[hardware/fab/](../hardware/fab/):

| Dosya | İçerik |
|---|---|
| `tulpar_gerber.zip` | Üreticiye gönderilecek paket: 8 bakır katmanı, maske, pasta, serigraf, kenar, Excellon delikleri |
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
python3 fanout_bga.py /tmp/tulpar.dsn  # BGA ve GND ped çıkışları + Specctra DSN
xvfb-run -a java -jar freerouting-1.9.0.jar -de /tmp/tulpar.dsn -do /tmp/tulpar.ses -mp 10 -mt 1
python3 finish_pcb.py /tmp/tulpar.ses  # oturum + ECO + labirent tamamlama + uzunluk + GND + DRC
python3 si_report.py                   # diferansiyel çift / grup uzunlukları
./export_fab.sh                        # Gerber, delik, dizgi, PDF
OCC_PYTHON=<cadquery-ocp kurulu python> python3 make_3d.py   # GLB + dokular
node render_3d.js ../3d ../../docs/img # 3D ekran görüntüleri (Playwright)
./copper_png.sh                        # yol görselleri
```

Hazır oturumu kullanmak için 3. adımı atlayıp `finish_pcb.py ../kicad/routing/tulpar.ses`
çalıştırın; sonuç depodakiyle aynıdır.

Notlar:
- `-mt 1` önemlidir. Freerouting'in çok iş parçacıklı optimizasyonu aralık ihlali üretebilir.
- Freerouting ekransız sunucuda `xvfb-run` ister.
- KiCad 7 Python'da karttan silinen öğelerin sarmalayıcıları bellekte tutulur
  (`_REMOVED`); aksi hâlde SWIG tip tablosu bozulur.

## 9.10 Testler

```bash
tools/run_tests.sh                       # tasarım, PCB, üretim, 3D, firmware dosya testleri + SI
tools/run_tests.sh <ardupilot-kaynak>    # + ArduPilot SITL uçuş testi
```

[tests/test_tulpar.py](../tests/test_tulpar.py) 22 test içerir:

| Grup | Denetlenen |
|---|---|
| Şematik | Elektriksel denetim (`check.py`) |
| PCB–şematik uyumu | Tüm parçalar kartta, ayak izleri ve ped ağları şematikle aynı |
| PCB kuralları | DRC hatası 0, bağlanmamış 0, 116×86 mm, 8 katman, GND düzlemleri dolu |
| Yerleşim | Kristal–FMU, pusula–manyetik kaynaklar, barometre ayrımı |
| Sinyal bütünlüğü | `si_report.py` sınırları |
| Üretim dosyaları | 14 Gerber katmanı, biçim, kenar ölçüsü, karttan güncel mi, delik sayısı, zip, dizgi/BOM |
| 3D | GLB geçerli |
| Firmware | SHA256, APJ kart kimliği ve imajı, gömülü `defaults.parm`, bootloader boyutu |

Son çalıştırma: **22/22 geçti**, SI tümü ✅. SITL sonuçları için [10. bölüm](10-firmware.md)'e bakın.

Bu testler tasarım ve dosya düzeyindedir. Kartın gerçekten çalıştığını
(güç, sensörler, iletişim, uçuş) yalnızca üretilmiş kartta,
[7. bölümdeki](07-test-ve-dogrulama.md) test planıyla doğrulayabilirsiniz.
