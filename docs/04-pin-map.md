# 4. STM32H753 Pin Map

This table is generated automatically from `firmware/ardupilot/TulparH7/hwdef.dat` (`tools/gen_pinmap.py`). Do not edit by hand.

Total assigned pins: **118**

| Pin | Signal | Peripheral / type | Extra |
|---|---|---|---|
| PA0 | `SCALED1_V3V3` | ADC1 | SCALE(2) |
| PA1 | `ETH_RMII_REF_CLK` | ETH1 |  |
| PA2 | `ETH_MDIO` | ETH1 |  |
| PA3 | `USART2_RX` | USART2 |  |
| PA4 | `SCALED2_V3V3` | ADC1 | SCALE(2) |
| PA5 | `SPI1_SCK` | SPI1 |  |
| PA7 | `ETH_RMII_CRS_DV` | ETH1 |  |
| PA8 | `I2C3_SCL` | I2C3 |  |
| PA9 | `VBUS` | INPUT | OPENDRAIN |
| PA10 | `IMU2_DRDY` | INPUT |  |
| PA11 | `OTG_FS_DM` | OTG1 |  |
| PA12 | `OTG_FS_DP` | OTG1 |  |
| PA13 | `JTMS-SWDIO` | SWD |  |
| PA14 | `JTCK-SWCLK` | SWD |  |
| PB0 | `SCALED3_V3V3` | ADC1 | SCALE(2) |
| PB1 | `VDD_5V_SENS` | ADC1 | SCALE(2) |
| PB2 | `SPI3_MOSI` | SPI3 |  |
| PB4 | `SDMMC2_D3` | SDMMC2 |  |
| PB5 | `SPI1_MOSI` | SPI1 |  |
| PB6 | `USART1_TX` | USART1 |  |
| PB7 | `USART1_RX` | USART1 |  |
| PB8 | `I2C1_SCL` | I2C1 |  |
| PB9 | `I2C1_SDA` | I2C1 |  |
| PB10 | `HEATER_EN` | OUTPUT | LOW GPIO(80) |
| PB11 | `ETH_RMII_TX_EN` | ETH1 |  |
| PB12 | `CAN2_RX` | CAN2 |  |
| PB13 | `CAN2_TX` | CAN2 |  |
| PB14 | `SDMMC2_D0` | SDMMC2 |  |
| PB15 | `SDMMC2_D1` | SDMMC2 |  |
| PC1 | `ETH_MDC` | ETH1 |  |
| PC2 | `ADC1_6V6` | ADC1 | SCALE(2) |
| PC3 | `ADC1_3V3` | ADC1 | SCALE(1) |
| PC4 | `ETH_RMII_RXD0` | ETH1 |  |
| PC5 | `ETH_RMII_RXD1` | ETH1 |  |
| PC6 | `USART6_TX` | USART6 |  |
| PC7 | `USART6_RX` | USART6 |  |
| PC8 | `UART5_RTS` | UART5 |  |
| PC9 | `UART5_CTS` | UART5 |  |
| PC10 | `SPI3_SCK` | SPI3 |  |
| PC11 | `SPI3_MISO` | SPI3 |  |
| PC12 | `UART5_TX` | UART5 |  |
| PC13 | `VDD_3V3_SD_CARD_EN` | OUTPUT | HIGH |
| PD0 | `CAN1_RX` | CAN1 |  |
| PD1 | `CAN1_TX` | CAN1 |  |
| PD2 | `UART5_RX` | UART5 |  |
| PD3 | `USART2_CTS` | USART2 |  |
| PD4 | `USART2_RTS` | USART2 |  |
| PD5 | `USART2_TX` | USART2 |  |
| PD6 | `SDMMC2_CK` | SDMMC2 |  |
| PD7 | `SDMMC2_CMD` | SDMMC2 |  |
| PD8 | `USART3_TX` | USART3 |  |
| PD9 | `USART3_RX` | USART3 |  |
| PD10 | `LED_SAFETY` | OUTPUT |  |
| PD13 | `TIM4_CH2` | TIM4 | PWM(5) GPIO(54) BIDIR |
| PD14 | `TIM4_CH3` | TIM4 | PWM(6) GPIO(55) |
| PE0 | `UART8_RX` | UART8 |  |
| PE1 | `UART8_TX` | UART8 |  |
| PE3 | `LED_RED` | OUTPUT | OPENDRAIN GPIO(90) HIGH |
| PE4 | `LED_GREEN` | OUTPUT | OPENDRAIN GPIO(91) HIGH |
| PE5 | `LED_BLUE` | OUTPUT | OPENDRAIN GPIO(92) HIGH |
| PE6 | `nARMED` | OUTPUT | HIGH |
| PE7 | `VDD_3V3_SENSORS3_EN` | OUTPUT | HIGH |
| PE8 | `UART7_TX` | UART7 |  |
| PE10 | `UART7_CTS` | UART7 |  |
| PE11 | `FMU_CAP1` | INPUT | GPIO(58) |
| PE15 | `VDD_5V_PERIPH_nOC` | INPUT | PULLUP |
| PF0 | `I2C2_SDA` | I2C2 |  |
| PF1 | `I2C2_SCL` | I2C2 |  |
| PF4 | `VDD_3V3_SENSORS2_EN` | OUTPUT | HIGH |
| PF5 | `SAFETY_IN` | INPUT | PULLDOWN |
| PF6 | `UART7_RX` | UART7 |  |
| PF7 | `SPI5_SCK` | SPI5 |  |
| PF8 | `UART7_RTS` | UART7 |  |
| PF9 | `TIM14_CH1` | TIM14 | GPIO(77) ALARM |
| PF11 | `SPI5_MOSI` | SPI5 |  |
| PF12 | `SCALED4_V3V3` | ADC1 | SCALE(2) |
| PF13 | `VDD_5V_HIPOWER_nOC` | INPUT | PULLUP |
| PF14 | `I2C4_SCL` | I2C4 |  |
| PF15 | `I2C4_SDA` | I2C4 |  |
| PG0 | `HW_VER_REV_DRIVE` | OUTPUT | LOW |
| PG1 | `VDD_BRICK_nVALID` | INPUT | PULLUP |
| PG2 | `VDD_BRICK2_nVALID` | INPUT | PULLUP |
| PG3 | `VDD_BRICK3_nVALID` | INPUT | PULLUP |
| PG4 | `nVDD_5V_PERIPH_EN` | OUTPUT | LOW |
| PG5 | `BARO2_INT` | INPUT |  |
| PG7 | `FRAM_CS` | CS |  |
| PG8 | `VDD_3V3_SENSORS4_EN` | OUTPUT | HIGH |
| PG9 | `SPI1_MISO` | SPI1 |  |
| PG10 | `nVDD_5V_HIPOWER_EN` | OUTPUT | LOW |
| PG11 | `SDMMC2_D2` | SDMMC2 |  |
| PG12 | `ETH_RMII_TXD1` | ETH1 |  |
| PG13 | `ETH_RMII_TXD0` | ETH1 |  |
| PG15 | `PHY_PWR_nEN` | OUTPUT | LOW |
| PH2 | `SPEKTRUM_PWR` | OUTPUT | HIGH GPIO(73) |
| PH3 | `XCVR1_STB` | OUTPUT | LOW |
| PH4 | `XCVR2_STB` | OUTPUT | LOW |
| PH5 | `IMU2_CS` | CS |  |
| PH6 | `TIM12_CH1` | TIM12 | PWM(7) GPIO(56) NODMA |
| PH7 | `SPI5_MISO` | SPI5 |  |
| PH8 | `I2C3_SDA` | I2C3 |  |
| PH9 | `TIM12_CH2` | TIM12 | PWM(8) GPIO(57) NODMA |
| PH10 | `TIM5_CH1` | TIM5 | PWM(4) GPIO(53) |
| PH11 | `TIM5_CH2` | TIM5 | PWM(3) GPIO(52) BIDIR |
| PH12 | `TIM5_CH3` | TIM5 | PWM(2) GPIO(51) |
| PH13 | `UART4_TX` | UART4 |  |
| PH14 | `UART4_RX` | UART4 |  |
| PH15 | `EXT_SPI_CS` | CS |  |
| PI0 | `TIM5_CH4` | TIM5 | PWM(1) GPIO(50) BIDIR |
| PI1 | `SPI2_SCK` | SPI2 |  |
| PI2 | `SPI2_MISO` | SPI2 |  |
| PI3 | `SPI2_MOSI` | SPI2 |  |
| PI4 | `BMI088_A_CS` | CS |  |
| PI5 | `TIM8_CH1` | TIM8 | RCININT PULLDOWN LOW |
| PI6 | `BMI088_DRDY_A` | INPUT |  |
| PI7 | `BMI088_DRDY_G` | INPUT |  |
| PI8 | `BMI088_G_CS` | CS |  |
| PI9 | `IMU1_CS` | CS |  |
| PI11 | `VDD_3V3_SENSORS1_EN` | OUTPUT | HIGH |
