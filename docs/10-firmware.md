# 10 — Varsayılan Yazılım (ArduPilot)

TULPAR H7, ArduPilot'un ChibiOS HAL'ı ile çalışır. Kart tanımı
`firmware/ardupilot/TulparH7/` içinde, derlenmiş varsayılan yazılım
`firmware/ardupilot/TulparH7/bin/` içindedir.

## 10.1 Hazır ikililer

| Dosya | İçerik |
|---|---|
| `TulparH7_bl.bin` / `.hex` | Bootloader (H7, 128 KB sektör 0). İlk kez SWD veya STM32 DFU ile yazılır |
| `arducopter.apj` | Çok rotorlu / helikopter |
| `arduplane.apj` | Sabit kanat / VTOL |
| `ardurover.apj` | Kara aracı / tekne |
| `ardusub.apj` | Su altı aracı |
| `SHA256SUMS` | Bütünlük özetleri |

Kaynak: ArduPilot `master` @ `5e0714da`, `APJ_BOARD_ID 7300`.

| Araç | Kullanılan flash | Boş flash (2 MB içinde) |
|---|---|---|
| Copter | 1 678 232 B | 287 848 B |
| Plane | 1 667 888 B | 298 192 B |
| Rover | 1 538 344 B | 427 736 B |
| Sub | 1 517 284 B | 448 784 B |

## 10.2 İlk yükleme

1. **Bootloader:** BOOT0 test noktasını (TP1) 3V3'e bağlayıp USB-C ile DFU moduna alın veya
   DEBUG (SWD) konnektöründen yazın:
   ```bash
   dfu-util -a 0 -s 0x08000000:leave -D TulparH7_bl.bin
   # veya
   openocd -f interface/stlink.cfg -f target/stm32h7x.cfg \
     -c "program TulparH7_bl.hex verify reset exit"
   ```
2. **Uygulama:** Kart yeniden başlatıldığında USB'de ArduPilot bootloader'ı görünür.
   Mission Planner'da *Load custom firmware*, QGroundControl'de *Custom firmware file*
   ile `.apj` seçilir veya komut satırından yüklenir:
   ```bash
   python3 ardupilot/Tools/scripts/uploader.py arducopter.apj
   ```
3. Sonraki güncellemeler yalnızca `.apj` ile yapılır, bootloader yerinde kalır.

## 10.3 Gömülü varsayılan parametreler (`defaults.parm`)

Bu değerler firmware'in ROMFS'ine gömülür. Kullanıcı parametreleri sıfırlandığında
bunlara döner.

| Parametre | Değer | Anlam |
|---|---|---|
| `NET_ENABLE`, `NET_DHCP` | 1, 0 | Ethernet açık, statik IP |
| `NET_IPADDR0..3`, `NET_NETMASK` | 192.168.144.14 /24 | Kart adresi |
| `NET_P1_TYPE`, `NET_P1_PROTOCOL`, `NET_P1_PORT` | 2, 2, 14550 | UDP sunucusu, MAVLink2 |
| `CAN_P1_DRIVER`, `CAN_P2_DRIVER` | 1, 1 | İki CAN hattında DroneCAN |
| `SERIAL1_PROTOCOL/BAUD` | 2 / 921 | TELEM1, MAVLink2, 921600 baud |
| `SERIAL2_PROTOCOL/BAUD` | 2 / 57 | TELEM2, MAVLink2, 57600 baud (radyo) |
| `SERIAL3_PROTOCOL`, `SERIAL4_PROTOCOL` | 5, 5 | GPS1, GPS2 |
| `EK3_IMU_MASK`, `INS_ENABLE_MASK` | 7, 7 | Üç IMU da EKF3'te |
| `BRD_HEAT_TARG` | 45 | IMU ısıtıcı hedefi (°C) |

Parametre adları ve değer anlamları ArduPilot kaynağında (`AP_Networking`,
`AP_SerialManager`, `AP_BoardConfig`) doğrulanmıştır.

Yer istasyonu bağlantısı için bilgisayara 192.168.144.x/24 adresi verip
`udpout:192.168.144.14:14550` ile bağlanın. USB ve TELEM1 de aynı anda kullanılabilir.

## 10.4 Kaynaktan derleme

```bash
tools/build_firmware.sh                 # build/ardupilot altına klonlar, hepsini derler
tools/build_firmware.sh ~/ardupilot copter
```

Betik hwdef dosyalarını ArduPilot ağacına kopyalar ve sırayla şunları yapar:
bootloader → `waf configure` → araçlar. Sonra çıktıları `bin/` altına kopyalayıp
`SHA256SUMS` dosyasını günceller.

**Derleyici notu:** ArduPilot resmi olarak `gcc-arm-none-eabi 10` ile derlenir.
Bu ikililer Ubuntu'nun `arm-none-eabi-gcc 13.2` sürümüyle derlendi. GCC 13,
ChibiOS `hal_mac_lld.c` içinde `-Werror=address` hatası verir. Bu yüzden betik
GCC > 10 algıladığında iki şey yapar: yerel ağaçta `CWARN`'a `-Wno-error=address`
ekler ve `--disable-Werror` ile yapılandırır. Uçuşa hazır sürüm için ArduPilot'un
önerdiği GCC 10 araç zinciri kullanılmalıdır.

## 10.4.1 SITL testi

[tools/sitl_test.py](../tools/sitl_test.py), ArduPilot SITL'de (Copter) Tulpar
varsayılanlarıyla çalışır:

1. SITL'i `copter.parm` + `TulparH7/defaults.parm` ile başlatır.
2. Her parametreyi tek tek okur ve dosyadaki değerle karşılaştırır.
3. GUIDED kipinde arm eder, 10 m kalkış yapar, LAND ile iner ve disarm eder.

```bash
tools/sitl_test.py <ardupilot-kaynak>      # ya da: tools/run_tests.sh <ardupilot-kaynak>
```

Son çalıştırma:

| Adım | Sonuç |
|---|---|
| Varsayılan parametreler | 14/21 doğru. Kalan 7 parametre yalnızca gerçek kartta var (NET_* ağ ayarları, BRD_HEAT_TARG). SITL'de bulunmazlar, BİLGİ olarak raporlanır |
| Kalkış öncesi denetim ve arm | ✅ |
| 10 m kalkış | ✅ 9,0 m |
| İniş ve disarm | ✅ |

SITL, uçuş yazılımının Tulpar varsayılanlarıyla kalkış ve inişi bozmadan
çalıştığını gösterir. Gerçek sensör, sürücü ve donanım davranışını
doğrulamaz: bunlar kart üretildikten sonra [7. bölümdeki](07-test-ve-dogrulama.md)
planla test edilir.

## 10.5 Kart kimliği

`APJ_BOARD_ID 7300` yalnızca yerel geliştirme içindir. Resmi ArduPilot derlemelerine
(firmware.ardupilot.org) girmek için `Tools/AP_Bootloader/board_types.txt` üzerinden
ArduPilot geliştiricilerinden kimlik alınmalı ve hwdef bir PR ile gönderilmelidir.

## 10.6 Donanım doğrulandıktan sonra yapılacaklar

- Sensör yönleri (`ROTATION_*`): prototip üzerinde ArduPilot'un *accelerometer
  orientation* kontrolüyle teyit edilmeli. PCB yerleşimi [09-pcb.md](09-pcb.md)
  içindedir.
- ICM-45686 sürücüsü ArduPilot'ta `Invensensev3` ailesi içindedir; kimlik
  (WHO_AM_I) ilk açılışta kontrol edilmeli.
- RM3100 ve BMP581/ICP-20100 adresleri şematikle aynıdır; I2C taraması ile teyit edilmeli.
