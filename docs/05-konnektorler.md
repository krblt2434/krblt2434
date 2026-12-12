# 5. Konnektörler ve IO MCU

Tüm harici konnektörler **JST-GH 1,25 mm** kullanır. Pin sırası Pixhawk Konnektör Standardı'na (DS-009) uyar, böylece piyasadaki GPS, telemetri ve CAN cihazları kabloyla doğrudan takılır. Pin 1 her zaman 5 V'tur.

| Konnektör | Pin | Sinyaller (pin 1 → n) | MCU kaynağı | 5V rayı |
|---|---|---|---|---|
| POWER1 | 6 | 5V, 5V, SCL, SDA, GND, GND | I2C2 / INA228 0x40 | giriş |
| POWER2 | 6 | 5V, 5V, SCL, SDA, GND, GND | I2C2 / INA228 0x41 | giriş |
| POWER3 | 2 (XT30) | VBAT, GND (7–60 V buck) | — | giriş |
| TELEM1 | 6 | 5V, TX, RX, CTS, RTS, GND | UART7 | HIPOWER (1,5 A) |
| TELEM2 | 6 | 5V, TX, RX, CTS, RTS, GND | UART5 | PERIPH |
| TELEM3 | 6 | 5V, TX, RX, CTS, RTS, GND | USART2 | PERIPH |
| GPS1 | 10 | 5V, TX, RX, SCL, SDA, SAFETY_SW, SAFETY_LED, 3V3, BUZZER, GND | USART1 + I2C1 | HIPOWER |
| GPS2 | 6 | 5V, TX, RX, SCL, SDA, GND | UART8 + I2C3 | PERIPH |
| SERIAL6 | 4 | 5V, TX, RX, GND | UART4 | PERIPH |
| CAN1 | 4 | 5V, CAN_H, CAN_L, GND | FDCAN1 | HIPOWER |
| CAN2 | 4 | 5V, CAN_H, CAN_L, GND | FDCAN2 | PERIPH |
| I2C | 4 | 5V, SCL, SDA, GND | I2C3 | PERIPH |
| ETH | 4 | TX+, TX-, RX+, RX- | LAN8742A | — |
| ADC | 6 | 5V, ADC_3V3, ADC_6V6, CAP1, nARMED, GND | PC3, PC2, PE11, PE6 | PERIPH |
| SPI (genişleme) | 7 | 5V, SCK, MISO, MOSI, CS, DRDY, GND | SPI4 / PH15 | PERIPH |
| FMU PWM | 10 | 5V(servo), PWM1…8, GND | TIM5/TIM4/TIM12 | servo rayı |
| IO PWM | 2,54 mm 2×8 + 1×8 | sinyal/GND + servo rayı (8 kanal) | IO MCU TIM2/3/4 | servo rayı |
| RC IN | 4 | 5V, SBUS/PPM, RSSI, GND | IO MCU PA8 / USART3 | PERIPH |
| DSM | 3 | 3V3 (PH2 ile anahtarlı), DATA, GND | IO MCU USART1 | — |
| DEBUG | 6 | 3V3, TX, RX, SWDIO, SWCLK, GND | USART3 + SWD | — |
| USB | USB-C | D+, D-, VBUS, CC | OTG_FS | — |
| microSD | push-push | SDMMC2 4-bit | — | 3V3_SD |

## IO MCU (STM32F103C8T6, 8 MHz HSE)

Pin ataması ArduPilot `iomcu` referansıyla birebir aynıdır. Bu sayede resmi `iofirmware_f103_8MHz_*` ikilileri değişiklik yapılmadan çalışır.

| IO pin | Fonksiyon |
|---|---|
| PA2 / PA3 | USART2 ↔ FMU USART6 (1,5 Mbit/s) |
| PA0, PA1 | IO PWM 1, 2 (TIM2) |
| PB8, PB9 | IO PWM 3, 4 (TIM4) |
| PA6, PA7, PB0, PB1 | IO PWM 5–8 (TIM3) |
| PA8 | PPM/SBUS RC girişi (TIM1 ICU) |
| PB10 / PB11 | USART3 SBUS çıkışı / girişi |
| PA10 | DSM (Spektrum) girişi |
| PC13 | Spektrum güç anahtarı |
| PA4 | VSERVO ölçümü |
| PA5 | RSSI analog |
| PB5 / PB13 | Güvenlik düğmesi / LED |
| PB15 | Amber durum LED'i |
| PC14 / PC15 | Donanım algılama (PULLDOWN / PULLUP dirençleri) |
