# TULPAR H7 — Üretim notları (PCB üreticisi ve dizgi firması için)

Bu dosya `export_fab.sh` ile Gerber paketine (`fab/tulpar_gerber.zip`) de konur.

## 1. Baskılı devre kartı

| Özellik | Değer |
|---|---|
| Boyut | 116 × 86 mm, dikdörtgen (`Edge_Cuts`) |
| Katman | 8 bakır, toplam 1.6 mm, FR-4 TG170 (veya muadili) |
| Katman sırası | F.Cu (sinyal) · In1 (GND) · In2 · In3 · In4 · In5 (sinyal/güç) · In6 (GND2) · B.Cu (sinyal) |
| Bakır | Dış 1 oz (35 µm, kaplama sonrası); iç 0.5 oz, In1/In6 1 oz tercih |
| En ince iz / boşluk | 0.10 / 0.10 mm |
| Via | 0.30 mm ped / 0.15 mm delik, açık-açık (through) — kör/gömülü via yok; mikro-via yok |
| Via kaplama | Lehim maskesiyle kapalı (tented); BGA altı via'lar **doldurulup kapatılabilir** (IPC-4761 Tip VII tercih) |
| Delik–bakır | ≥ 0.15 mm |
| Bakır–kenar | ≥ 0.30 mm |
| Yüzey | ENIG (BGA ve 0.4 mm adımlı LGA/QFN için düz yüzey gerekli) |
| Lehim maskesi | Yeşil veya siyah, her iki yüz; maske köprüsü 0.08 mm'ye kadar |
| Serigrafi | Beyaz, üst yüz |
| Sınıf | IPC-6012 Sınıf 2, %100 elektriksel test (flying probe) |

### Empedans kontrolü (sipariş notuna yazılmalı)

| Ağ | Hedef | Katman |
|---|---|---|
| USB D+/D− | 90 Ω diferansiyel | F.Cu (In1 GND referans) |
| Ethernet TX±/RX± (PHY–manyetik) | 100 Ω diferansiyel | F.Cu |
| RMII (50 MHz REF_CLK dahil) | 50 Ω tek uçlu | F.Cu / iç katman |

Şu anki iz genişlikleri otomatik çizimden gelir (0.10 mm sinyal). Üreticiden
katman yığını (prepreg/çekirdek kalınlıkları, εr) alınınca bu ağların genişlik ve
aralıkları yeniden hesaplanmalı; üretici "impedance adjust" ile genişliği ayarlayabilir
(izin verin). Uzunluk ve çift eşleşmesi `si_report.py` ile doğrulanmıştır.

## 2. Dizgi (montaj)

* Dosyalar: `fab/tulpar_pos.csv` (dizgi koordinatları, mm; orijin kartın sol alt köşesi, X sağa, Y yukarı),
  `fab/tulpar_bom_montaj.csv` (montaj BOM'u: gerilim, dielektrik, tolerans, montaj tipi).
* **Tek yüz dizgi:** tüm SMD parçalar üst yüzde. Alt yüzde parça yok.
* **THT:** J1 (IO SWD 1.27 mm başlık), J6 (XT30), J20 (2×8 PWM başlığı), J21 (1×8 servo rayı)
  — elle veya seçici lehim. J2 (USB-C) SMD + kılıf ayakları: kılıf ayakları dalga/el lehimi ister.
* **Takılmaz (DNP):** JP1, JP2 (CAN sonlandırma lehim köprüleri, açık bırakılır).
* **Stencil:** 0.10–0.12 mm (4–5 mil), lazer kesim, elektro-parlatılmış. 0.4 mm adımlı
  UFBGA176 (U1) ve MLF-28 (RM3100 ASIC) için ayak izi ped boyutlarında açıklık.
* **Profil:** kurşunsuz SAC305, JEDEC J-STD-020; sensörler (BMI088, BMP581, ICP-20100,
  ICM-*) için üreticinin önerdiği en yüksek sıcaklık 260 °C'yi aşmayın.
* **Nem:** MSL 3 parçalar (STM32 BGA, IMU'lar, barometreler) açılmış ambalajdan 168 saatten
  uzun beklediyse 125 °C'de pişirilmeli.

### Parçaya özel uyarılar

| Parça | Uyarı |
|---|---|
| U1 STM32H753 (UFBGA176) | Dizgi sonrası **röntgen (AXI)** muayenesi: köprü ve boşluk (void) < %25 |
| RM3100 ASIC (U8, PNI 13156) | Alt yüzdeki açık pad **lehimlenmez** (ayak izinde ped yok — PNI kılavuzu) |
| Z bobini (PNI 13101) | Polarite işareti pad 1 tarafına (serigrafi ●). Ters takılırsa Z ekseni ters okur |
| X/Y bobinleri (PNI 13104) | Polaritesiz görünür ama yön önemlidir; dizgi dosyasındaki açıyla takılmalı |
| BMP581 | Gövde altında maske ve bakır yok (datasheet önerisi) — ped dışına lehim taşmamalı; yıkamada basınç portuna su/IPA kaçırmayın, **yıkanmayan (no-clean) flux** önerilir |
| ICP-20100, BMP581 | Basınç deliğini bantla/maskeyle kapatmayın; konformal kaplamada maskeleyin |
| T1 HX1188NL | Pulse kara deseniyle; gövde 12,7 mm (genel SOIC-16W'den uzun) — muadil parça seçilirse ayak izi kontrol edilmeli |
| C47, C48, C49 (VBAT3) | 100 V'luk parça (7–60 V giriş) — yerine düşük gerilimli parça konmamalı |

### Pasif parça seçimi

* Dirençler: %1, 0402 ≥ 1/16 W (aksi BOM'da yazıyorsa o).
* Kondansatörler: `tulpar_bom_montaj.csv` içindeki **Gerilim_min** ve **Dielektrik**
  sütunlarına uyun. 3V3 rayları ≥ 6.3 V, 5 V rayları ≥ 10 V, buck önyükleme ≥ 16 V,
  CAN sonlandırma ≥ 50 V. ≤ 1 nF ve kristal kondansatörleri C0G/NP0.
  DC öngerilim kaybı nedeniyle 10 µF/22 µF 0805 parçalarda bir üst gerilim sınıfı tercih edilir.

## 3. Dizgi sonrası kontrol (fabrikada yapılabilecek)

1. AOI (tüm yüz) ve U1 için röntgen.
2. Güç vermeden önce raylar arası kısa devre ölçümü: VBAT3, VDD_5V_IN, +3V3_FMU, +3V3_SENS1..4 → GND.
3. Akım sınırlı (100 mA) 5 V ile USB'den ilk enerji; +3V3_FMU = 3.30 V ±%3.

İlk çalıştırma, sensör yönelim (ROTATION) kontrolü, pusula Z polaritesi ve uçuş öncesi
testler için `docs/07-test-ve-dogrulama.md`'ye bakın.

## 4. Datasheet doğrulaması

Tüm özel semboller ve ayak izleri üretici datasheet'leriyle karşılaştırılmıştır
(BMI088, ICM-42688-P, ICM-45686, BMP581, ICP-20100, RM3100, HX1188NL, TPS22918).
Ayrıntı: `docs/08-sematik.md` §8.4. Sipariş öncesi kalan tek teyit: üreticinin
katman yığınına göre empedanslı hatların iz genişlikleri (§1).
