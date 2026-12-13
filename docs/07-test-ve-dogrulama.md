# 7. Test ve Doğrulama Planı

| # | Aşama | Test | Kabul ölçütü |
|---|---|---|---|
| 1 | Yazılım | `tools/validate_hwdef.sh` | hwdef + bootloader hatasız işlenir |
| 2 | Çıplak kart | Güç rayları (yükte) | 3V3 ±%2, 5V ±%3, dalgalanma < 20 mVpp |
| 3 | Çıplak kart | Güç girişi geçişi (P1→P2→P3) | FMU resetlenmez, düşüş < 100 mV |
| 4 | Bootloader | SWD ile yükleme, DFU, USB | ArduPilot bootloader USB'de görünür |
| 5 | Firmware | Sensör algılama | 3 IMU, 2 baro, 1 pusula `INS`/`BARO`/`COMPASS` listesinde |
| 5a | Firmware | Sensör yönelimi | Kart düz ve burun (+X) kuzeyde: her IMU ivmesi Z ≈ −9,8, burun dik yukarı tutulunca X ≈ +9,8; gerekirse `INSn_ROTATION`/hwdef `ROTATION` düzeltilir |
| 5b | Firmware | Pusula (RM3100) eksen/polarite | Kart düz döndürülünce yön 0→360° düzgün artar; ters çevrilince MAG_Z işaret değiştirir. Z ters ise Z bobini ters takılmıştır (bkz. `hardware/URETIM_NOTLARI.md`) |
| 6 | Firmware | Sensör rayı güç döngüsü | SENSn_EN kapat/aç sonrası sensör yeniden algılanır |
| 7 | Firmware | Isıtıcı | -20 °C'de 10 dk içinde 45 ±1 °C |
| 8 | Firmware | IO failsafe | FMU durdurulunca IO, RC'yi çıkışlara aktarır |
| 9 | Arayüz | Tüm UART'lar loopback 921600 baud | 10⁶ bayt, 0 hata |
| 10 | Arayüz | CAN1/2, DroneCAN GPS + ESC | Hata sayacı 0, 1 saat |
| 11 | Arayüz | Ethernet MAVLink UDP | 100 Mbit link, MAVLink kayıpsız |
| 12 | Arayüz | 16 PWM + DShot600 çift yönlü | Osiloskopta zamanlama doğru, RPM telemetrisi okunur |
| 13 | Çevre | Termal döngü -40…+85 °C, 50 döngü | Fonksiyonel kayıp yok |
| 14 | Çevre | Titreşim (20–2000 Hz, 7,7 g rms) | IMU klip sayısı 0 |
| 15 | EMC | ESD ±8 kV temas (IEC 61000-4-2) | Reset yok |
| 16 | Uçuş | Multikopter + VTOL test uçuşları | EKF yenilikleri normal, IMU tutarlılığı < 0,5 m/s² |
