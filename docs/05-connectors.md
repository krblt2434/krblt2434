# 5. Connectors and IO MCU

All external connectors use **JST-GH 1.25 mm**. The pin order follows the Pixhawk Connector Standard (DS-009), so off-the-shelf GPS, telemetry and CAN devices plug in directly. Pin 1 is always 5 V.

| Connector | Pins | Signals (pin 1 → n) | MCU source | 5V rail |
|---|---|---|---|---|
| POWER1 | 6 | 5V, 5V, SCL, SDA, GND, GND | I2C2 / INA228 0x40 | input |
| POWER2 | 6 | 5V, 5V, SCL, SDA, GND, GND | I2C2 / INA228 0x41 | input |
| POWER3 | 2 (XT30) | VBAT, GND (7–60 V buck) | — | input |
| TELEM1 | 6 | 5V, TX, RX, CTS, RTS, GND | UART7 | HIPOWER (1.5 A) |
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
| SPI (expansion) | 7 | 5V, SCK, MISO, MOSI, CS, DRDY, GND | SPI4 / PH15 | PERIPH |
| FMU PWM | 10 | 5V(servo), PWM1…8, GND | TIM5/TIM4/TIM12 | servo rail |
| IO PWM | 2.54 mm 2×8 + 1×8 | signal/GND + servo rail (8 channels) | IO MCU TIM2/3/4 | servo rail |
| RC IN | 4 | 5V, SBUS/PPM, RSSI, GND | IO MCU PA8 / USART3 | PERIPH |
| DSM | 3 | 3V3 (switched by PH2), DATA, GND | IO MCU USART1 | — |
| DEBUG | 6 | 3V3, TX, RX, SWDIO, SWCLK, GND | USART3 + SWD | — |
| USB | USB-C | D+, D-, VBUS, CC | OTG_FS | — |
| microSD | push-push | SDMMC2 4-bit | — | 3V3_SD |

## IO MCU (STM32F103C8T6, 8 MHz HSE)

The pin assignment is identical to the ArduPilot `iomcu` reference, so the official `iofirmware_f103_8MHz_*` binaries run unmodified.

| IO pin | Function |
|---|---|
| PA2 / PA3 | USART2 ↔ FMU USART6 (1.5 Mbit/s) |
| PA0, PA1 | IO PWM 1, 2 (TIM2) |
| PB8, PB9 | IO PWM 3, 4 (TIM4) |
| PA6, PA7, PB0, PB1 | IO PWM 5–8 (TIM3) |
| PA8 | PPM/SBUS RC input (TIM1 ICU) |
| PB10 / PB11 | USART3 SBUS output / input |
| PA10 | DSM (Spektrum) input |
| PC13 | Spektrum power switch |
| PA4 | VSERVO measurement |
| PA5 | RSSI analog |
| PB5 / PB13 | Safety switch / LED |
| PB15 | Amber status LED |
| PC14 / PC15 | Hardware detection (PULLDOWN / PULLUP resistors) |
