#!/usr/bin/env python3
"""TULPAR H7 şematik üreteci.

Kullanım:  python3 hardware/schgen/gen.py
Çıktı:     hardware/kicad/*.kicad_sch, tulpar.kicad_sym, proje dosyaları,
           hardware/kicad/pin_report.csv, hardware/kicad/design.json

FMU pin bağlantıları doğrudan firmware/ardupilot/TulparH7/hwdef.dat
dosyasından okunur; böylece şematik ile firmware birbirinden ayrışamaz.
"""
import csv
import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'hardware', 'kicad')
HWDEF = os.path.join(ROOT, 'firmware', 'ardupilot', 'TulparH7', 'hwdef.dat')

from schematic import Design, NC          # noqa: E402
import custom_symbols                     # noqa: E402

CUSTOM_LIB = custom_symbols.library_text()
d = Design('tulpar', 'TULPAR H7 Uçuş Kontrol Kartı', CUSTOM_LIB)

# ----------------------------------------------------------------------------
# Yardımcılar
# ----------------------------------------------------------------------------
_refs = defaultdict(int)


def ref(prefix):
    _refs[prefix] += 1
    return f'{prefix}{_refs[prefix]}'


FP_R = 'Resistor_SMD:R_0402_1005Metric'
FP_C = 'Capacitor_SMD:C_0402_1005Metric'
FP_C0603 = 'Capacitor_SMD:C_0603_1608Metric'
FP_C0805 = 'Capacitor_SMD:C_0805_2012Metric'
FP_C1206 = 'Capacitor_SMD:C_1206_3216Metric'


def R(s, value, a, b, fp=FP_R):
    return s.add(ref('R'), 'Device:R', value, {'#1': a, '#2': b}, footprint=fp)


def C(s, value, a, b='GND', fp=None):
    if fp is None:
        fp = {'10u': FP_C0805, '22u': FP_C0805, '4.7u': FP_C0603, '2.2u': FP_C0603,
              '4.7u/100V': FP_C1206, '1n/2kV': FP_C1206}.get(value, FP_C)
    return s.add(ref('C'), 'Device:C', value, {'#1': a, '#2': b}, footprint=fp)


def FB(s, a, b, value='BLM15PX121SN1'):
    return s.add(ref('FB'), 'Device:FerriteBead_Small', value, {'#1': a, '#2': b},
                 footprint='Inductor_SMD:L_0402_1005Metric')


def PWR_FLAG(s, net):
    d.power_flags.append(net)
    return s.add(ref('#FLG'), 'power:PWR_FLAG', 'PWR_FLAG', {'pwr': net}, footprint='')


def TP(s, net):
    return s.add(ref('TP'), 'Connector:TestPoint', net, {'#1': net},
                 footprint='TestPoint:TestPoint_Pad_D1.0mm')


def GH(s, name, nets):
    """JST-GH 1.25 mm yatay SMD konnektör."""
    n = len(nets)
    fp = f'Connector_JST:JST_GH_SM{n:02d}B-GHS-TB_1x{n:02d}-1MP_P1.25mm_Horizontal'
    conn = {f'#{i + 1}': net for i, net in enumerate(nets)}
    return s.add(ref('J'), f'Connector_Generic:Conn_01x{n:02d}', name, conn, footprint=fp)


def ESD4(s, lines):
    """TPD4E05U06: 4 kanal ESD (D1+, D1-, D2+, D2-)."""
    lines = list(lines) + [NC] * (4 - len(lines))
    return s.add(ref('U'), 'Power_Protection:TPD4E05U06DQA', 'TPD4E05U06DQAR',
                 {'D1+': lines[0], 'D1-': lines[1], 'D2+': lines[2], 'D2-': lines[3], 'GND': 'GND', 'NC': NC})


# ----------------------------------------------------------------------------
# hwdef.dat okuma ve FMU ağ adları
# ----------------------------------------------------------------------------
def parse_hwdef(path):
    pins = []
    for line in open(path, encoding='utf-8'):
        line = line.split('#')[0].strip()
        m = re.match(r'^(P[A-K]\d+)\s+(\S+)\s+(\S+)(.*)$', line)
        if m:
            pins.append((m.group(1), m.group(2), m.group(3), m.group(4)))
    return pins


RENAME = {
    'OTG_FS_DM': 'USB_DM', 'OTG_FS_DP': 'USB_DP', 'VBUS': 'USB_VBUS_SENS',
    'JTMS-SWDIO': 'FMU_SWDIO', 'JTCK-SWCLK': 'FMU_SWCLK',
    'UART7_TX': 'TELEM1_TX', 'UART7_RX': 'TELEM1_RX', 'UART7_RTS': 'TELEM1_RTS', 'UART7_CTS': 'TELEM1_CTS',
    'UART5_TX': 'TELEM2_TX', 'UART5_RX': 'TELEM2_RX', 'UART5_RTS': 'TELEM2_RTS', 'UART5_CTS': 'TELEM2_CTS',
    'USART2_TX': 'TELEM3_TX', 'USART2_RX': 'TELEM3_RX', 'USART2_RTS': 'TELEM3_RTS', 'USART2_CTS': 'TELEM3_CTS',
    'USART1_TX': 'GPS1_TX', 'USART1_RX': 'GPS1_RX', 'UART8_TX': 'GPS2_TX', 'UART8_RX': 'GPS2_RX',
    'UART4_TX': 'SER6_TX', 'UART4_RX': 'SER6_RX', 'USART3_TX': 'DEBUG_TX', 'USART3_RX': 'DEBUG_RX',
    'USART6_TX': 'FMU_TO_IO', 'USART6_RX': 'IO_TO_FMU',
    'SCALED1_V3V3': 'VBAT3_SENS', 'SCALED2_V3V3': 'ADC_SPARE', 'SCALED3_V3V3': 'HW_VER_SENS',
    'SCALED4_V3V3': 'HW_REV_SENS', 'ADC1_6V6': 'ADC_6V6_DIV', 'ADC1_3V3': 'ADC_3V3_PROT',
    'SPI1_SCK': 'IMU1_SCK', 'SPI1_MOSI': 'IMU1_MOSI', 'SPI1_MISO': 'IMU1_MISO',
    'SPI2_SCK': 'IMU2_SCK', 'SPI2_MOSI': 'IMU2_MOSI', 'SPI2_MISO': 'IMU2_MISO',
    'SPI3_SCK': 'IMU3_SCK', 'SPI3_MOSI': 'IMU3_MOSI', 'SPI3_MISO': 'IMU3_MISO',
    'SPI5_SCK': 'FRAM_SCK', 'SPI5_MOSI': 'FRAM_MOSI', 'SPI5_MISO': 'FRAM_MISO',
    'CAN1_RX': 'CAN1_RXD', 'CAN1_TX': 'CAN1_TXD', 'CAN2_RX': 'CAN2_RXD', 'CAN2_TX': 'CAN2_TXD',
    'XCVR1_STB': 'CAN1_STB', 'XCVR2_STB': 'CAN2_STB',
    'I2C1_SCL': 'GPS1_SCL', 'I2C1_SDA': 'GPS1_SDA',
    'SDMMC2_CK': 'SD_CLK', 'SDMMC2_CMD': 'SD_CMD', 'SDMMC2_D0': 'SD_D0', 'SDMMC2_D1': 'SD_D1',
    'SDMMC2_D2': 'SD_D2', 'SDMMC2_D3': 'SD_D3',
    'TIM14_CH1': 'BUZZER', 'TIM8_CH1': 'FMU_RCIN',
    'VDD_3V3_SENSORS1_EN': 'SENS1_EN', 'VDD_3V3_SENSORS2_EN': 'SENS2_EN',
    'VDD_3V3_SENSORS3_EN': 'SENS3_EN', 'VDD_3V3_SENSORS4_EN': 'SENS4_EN', 'VDD_3V3_SD_CARD_EN': 'SD_PWR_EN',
}


def fmu_net(label, func, rest):
    m = re.search(r'PWM\((\d+)\)', rest)
    if m:
        return f'FMU_PWM{m.group(1)}'
    return RENAME.get(label, label)


HWDEF_PINS = parse_hwdef(HWDEF)

# hwdef'te olmayan ama şemada kullanılan FMU pinleri
FMU_EXTRA = {
    'PH0': 'FMU_OSC_IN', 'PH1': 'FMU_OSC_OUT',
    'PE12': 'EXT_SPI_SCK', 'PE13': 'EXT_SPI_MISO', 'PE14': 'EXT_SPI_MOSI', 'PF3': 'EXT_SPI_DRDY',
}

# ============================================================================
# Sayfa 1: FMU (STM32H753)
# ============================================================================
s = d.sheet('fmu', 'FMU — STM32H753', paper='A1')
s.note('FMU: STM32H753IIK6 (UFBGA176+25). GPIO bağlantıları hwdef.dat dosyasından otomatik üretilir.')
s.note('Her VDD topu için 100 nF (topun yanına), VCAP için 2x 2.2 uF düşük ESR. VDDA/VREF+ ferrit ile ayrılır.')

_, h7pins, _ = d.sym('MCU_ST_STM32H7:STM32H753IIKx')
h7names = {p['name'] for p in h7pins}
fmu = {}
for pin, label, func, rest in HWDEF_PINS:
    name = pin if pin in h7names else pin + '_C'
    assert name in h7names, f'{pin} sembolde yok'
    fmu[name] = fmu_net(label, func, rest)
for pin, net in FMU_EXTRA.items():
    assert pin not in fmu, pin
    fmu[pin] = net
for p in h7pins:
    if re.match(r'^P[A-K]\d+(_C)?$', p['name']) and p['name'] not in fmu:
        fmu[p['name']] = NC
for p in h7pins:
    if p['name'] == 'VCAP':
        fmu['#' + p['number']] = 'FMU_VCAP_' + p['number']
fmu.update({'VDD': '+3V3_FMU', 'VSS': 'GND', 'VSSA': 'GND', 'VREF-': 'GND', 'VDDA': '+3V3_FMU_A',
            'VREF+': '+3V3_FMU_A', 'VBAT': '+3V3_FMU', 'VDD33_USB': '+3V3_FMU',
            'PDR_ON': '+3V3_FMU', 'BOOT0': 'FMU_BOOT0', 'NRST': 'FMU_NRST'})
s.add(ref('U'), 'MCU_ST_STM32H7:STM32H753IIKx', 'STM32H753IIK6', fmu)

n_vdd = sum(1 for p in h7pins if p['name'] == 'VDD')
for _ in range(n_vdd):
    C(s, '100n', '+3V3_FMU')
C(s, '4.7u', '+3V3_FMU')
C(s, '4.7u', '+3V3_FMU')
for p in h7pins:
    if p['name'] == 'VCAP':
        C(s, '2.2u', 'FMU_VCAP_' + p['number'])
FB(s, '+3V3_FMU', '+3V3_FMU_A')
PWR_FLAG(s, '+3V3_FMU_A')
C(s, '1u', '+3V3_FMU_A')
C(s, '100n', '+3V3_FMU_A')
C(s, '10n', '+3V3_FMU_A')
# saat: 16 MHz
s.add(ref('Y'), 'Device:Crystal_GND24', '16MHz ±10ppm', {'#1': 'FMU_OSC_IN', '#3': 'FMU_OSC_OUT', '#2': 'GND', '#4': 'GND'},
      footprint='Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm', fields={'MPN': '7M-16.000MAAJ-T'})
C(s, '10p', 'FMU_OSC_IN')
C(s, '10p', 'FMU_OSC_OUT')
# boot / reset
R(s, '10k', 'FMU_BOOT0', 'GND')
TP(s, 'FMU_BOOT0')
C(s, '100n', 'FMU_NRST')
# durum LED'i (RGB, ortak anot)
s.add(ref('D'), 'Device:LED_RABG', 'ASMB-MTB1-0A3A2', {'A': '+3V3_FMU', 'RK': 'LED_R_K', 'GK': 'LED_G_K', 'BK': 'LED_B_K'},
      footprint='LED_SMD:LED_Avago_PLCC4_3.2x2.8mm_CW')
R(s, '1k', 'LED_R_K', 'LED_RED')
R(s, '1k', 'LED_G_K', 'LED_GREEN')
R(s, '1k', 'LED_B_K', 'LED_BLUE')
# FRAM
s.add(ref('U'), 'tulpar:FM25V02A', 'FM25V02A-DGTR', {'VDD': '+3V3_FMU', 'VSS': 'GND', '~{S}': 'FRAM_CS', 'C': 'FRAM_SCK',
      'D': 'FRAM_MOSI', 'Q': 'FRAM_MISO', '~{W}': '+3V3_FMU', '~{HOLD}': '+3V3_FMU'})
C(s, '100n', '+3V3_FMU')
R(s, '10k', 'FRAM_CS', '+3V3_FMU')
# donanım sürüm / revizyon bölücüleri (PG0 ile sürülür)
R(s, '10k', 'HW_VER_REV_DRIVE', 'HW_VER_SENS')
R(s, '10k', 'HW_VER_SENS', 'GND')          # sürüm A: 1/2
R(s, '10k', 'HW_VER_REV_DRIVE', 'HW_REV_SENS')
R(s, '4.7k', 'HW_REV_SENS', 'GND')         # revizyon A
TP(s, 'nARMED')
TP(s, 'ADC_SPARE')

# ============================================================================
# Sayfa 2: Sensörler
# ============================================================================
s = d.sheet('sensors', 'Sensörler — 3 IMU, 2 baro, pusula, ısıtıcı', paper='A2')
s.note('Her IMU ayrı SPI hattında ve ayrı LDO (SENS1..3) üzerindedir; baro + pusula SENS4 üzerindedir.')
s.note('IMU alt kartı ısıtıcısı: 2x 33R paralel @ VDD_5V_IN = ~1.5 W, PB10 PWM ile 45 °C.')

s.add(ref('U'), 'tulpar:ICM-45686', 'ICM-45686', {'VDD': '+3V3_SENS1', 'VDDIO': '+3V3_SENS1', 'GND': 'GND',
      'AP_CS': 'IMU1_CS', 'AP_SCLK': 'IMU1_SCK', 'AP_SDIO': 'IMU1_MOSI', 'AP_SDO': 'IMU1_MISO',
      'INT1': NC, 'INT2/FSYNC/CLKIN': NC})
C(s, '100n', '+3V3_SENS1')
C(s, '100n', '+3V3_SENS1')
C(s, '1u', '+3V3_SENS1')

s.add(ref('U'), 'tulpar:ICM-42688-P', 'ICM-42688-P', {'VDD': '+3V3_SENS2', 'VDDIO': '+3V3_SENS2', 'GND': 'GND',
      'AP_CS': 'IMU2_CS', 'AP_SCL/AP_SCLK': 'IMU2_SCK', 'AP_SDA/AP_SDIO': 'IMU2_MOSI',
      'AP_SDO/AP_AD0': 'IMU2_MISO', 'INT1': 'IMU2_DRDY', 'INT2/FSYNC/CLKIN': NC})
C(s, '100n', '+3V3_SENS2')
C(s, '100n', '+3V3_SENS2')
C(s, '1u', '+3V3_SENS2')

s.add(ref('U'), 'tulpar:BMI088', 'BMI088', {'VDD': '+3V3_SENS3', 'VDDIO': '+3V3_SENS3', 'GNDA': 'GND', 'GNDIO': 'GND',
      'PS': 'GND', 'SCK': 'IMU3_SCK', 'SDI': 'IMU3_MOSI', 'SDO1': 'IMU3_MISO', 'SDO2': 'IMU3_MISO',
      'CSB1': 'BMI088_A_CS', 'CSB2': 'BMI088_G_CS', 'INT1': 'BMI088_DRDY_A', 'INT3': 'BMI088_DRDY_G',
      'INT2': NC, 'INT4': NC})
C(s, '100n', '+3V3_SENS3')
C(s, '100n', '+3V3_SENS3')
C(s, '1u', '+3V3_SENS3')

for cs in ('IMU1_CS', 'IMU2_CS', 'BMI088_A_CS', 'BMI088_G_CS'):
    R(s, '10k', cs, '+3V3_FMU')     # CS'ler boştayken pasif

# ICP-20100: CSB yüksek = I2C; AD0 yüksek = 0x64 (hwdef: BARO ICP201XX I2C:0:0x64); RESV -> GND
s.add(ref('U'), 'tulpar:ICP-20100', 'ICP-20100', {'VDD': '+3V3_SENS4', 'VDDIO': '+3V3_SENS4', 'VSS': 'GND',
      'SCL': 'I2C4_SCL', 'SDA/SDIO/SDI': 'I2C4_SDA', 'CSB': '+3V3_SENS4', 'SDO/AD0': '+3V3_SENS4',
      'RESV': 'GND', 'INT': NC})
C(s, '100n', '+3V3_SENS4')
C(s, '1u', '+3V3_SENS4')

# BMP581: CSB yüksek = I2C; SDO düşük = 0x46 (hwdef: BARO BMP581 I2C:2:0x46)
s.add(ref('U'), 'tulpar:BMP581', 'BMP581', {'VDD': '+3V3_SENS4', 'VDDIO': '+3V3_SENS4', 'VSS': 'GND',
      'SCK': 'I2C2_SCL', 'SDI': 'I2C2_SDA', 'SDO': 'GND', 'CSB': '+3V3_SENS4', 'INT': 'BARO2_INT'})
C(s, '100n', '+3V3_SENS4')

# RM3100 = MagI2C ASIC + 2x Sen-XY-f + Sen-Z-f (PNI kılavuzu Doc 1017252 şekil 4-2).
# Her eksen: DRVP -[121R]- (INP, bobin ucu 1)   bobin ucu 2 (INN) -[121R]- DRVN.
# Bobin yönleri şekil 4-4 (NED): X ileri (+x), Y sağ (+y kart görünüşü), Z aşağı.
s.add(ref('U'), 'tulpar:RM3100_MagI2C', 'RM3100', {'AVDD': '+3V3_SENS4', 'DVDD': '+3V3_SENS4',
      'AVSS': 'GND', 'DVSS': 'GND', 'RES': 'GND', 'I2CEN': '+3V3_SENS4',
      'SCLK/SCL': 'I2C4_SCL', 'MOSI/SDA': 'I2C4_SDA', 'SSN/SA0': 'GND', 'MISO/SA1': 'GND',
      'DRDY': NC, 'REXT': 'MAG_REXT', 'NC': NC,
      'XDRVP': 'MAG_XDRVP', 'XINP': 'MAG_XP', 'XINN': 'MAG_XN', 'XDRVN': 'MAG_XDRVN',
      'YDRVP': 'MAG_YDRVP', 'YINP': 'MAG_YP', 'YINN': 'MAG_YN', 'YDRVN': 'MAG_YDRVN',
      'ZDRVP': 'MAG_ZDRVP', 'ZINP': 'MAG_ZP', 'ZINN': 'MAG_ZN', 'ZDRVN': 'MAG_ZDRVN'})
C(s, '100n', '+3V3_SENS4')
C(s, '10u', '+3V3_SENS4')
R(s, '33k 1%', 'MAG_REXT', 'GND')                      # REXT: yüksek hızlı saat (tablo 3-1)
for ax in 'XYZ':                                       # bias dirençleri Rb = 121 Ω (tablo 3-1)
    R(s, '121R 1%', f'MAG_{ax}DRVP', f'MAG_{ax}P')
    R(s, '121R 1%', f'MAG_{ax}DRVN', f'MAG_{ax}N')
s.add(ref('L'), 'tulpar:Sen-XY-f', 'Sen-XY-f', {'DRVP': 'MAG_XP', 'DRVN': 'MAG_XN'})
s.add(ref('L'), 'tulpar:Sen-XY-f', 'Sen-XY-f', {'DRVP': 'MAG_YP', 'DRVN': 'MAG_YN'})
s.add(ref('L'), 'tulpar:Sen-Z-f', 'Sen-Z-f', {'DRVN': 'MAG_ZN', 'DRVP': 'MAG_ZP'})

s.add(ref('U'), 'Security:ATECC608B-SSHDA', 'ATECC608B-SSHDA', {'VCC': '+3V3_SENS4', 'GND': 'GND',
      'SDA': 'I2C4_SDA', 'SCL': 'I2C4_SCL'})
C(s, '100n', '+3V3_SENS4')

R(s, '2.2k', 'I2C4_SCL', '+3V3_SENS4')
R(s, '2.2k', 'I2C4_SDA', '+3V3_SENS4')
R(s, '2.2k', 'I2C2_SCL', '+3V3_FMU')
R(s, '2.2k', 'I2C2_SDA', '+3V3_FMU')

# IMU ısıtıcı
s.add(ref('Q'), 'Transistor_FET:AO3400A', 'AO3400A', {'G': 'HEATER_G', 'S': 'GND', 'D': 'HEATER_D'})
R(s, '100', 'HEATER_EN', 'HEATER_G')
R(s, '100k', 'HEATER_G', 'GND')
R(s, '33 1W', 'VDD_5V_IN', 'HEATER_D', fp='Resistor_SMD:R_2512_6332Metric')
R(s, '33 1W', 'VDD_5V_IN', 'HEATER_D', fp='Resistor_SMD:R_2512_6332Metric')

# ============================================================================
# Sayfa 3: Güç
# ============================================================================
s = d.sheet('power', 'Güç — 3 giriş, LDO\'lar, yük anahtarları', paper='A1')
s.note('LTC4417 öncelik: V1=POWER1 > V2=POWER2 > V3=POWER3 (buck). USB, Schottky ile en düşük öncelik.')
s.note('UV/OV bölücü (787k/52.3k/169k): UV ~4.56 V, OV ~5.97 V. EN, ~SHDN, CAS, HYS bağlantısı datasheet ile doğrulanmalı.')

lt = {'V1': 'VDD_BRICK1', 'V2': 'VDD_BRICK2', 'V3': 'VDD_BRICK3', 'VOUT': 'VDD_5V_IN', 'GND': 'GND', 'PAD': 'GND',
      '~{VALID1}': 'VDD_BRICK_nVALID', '~{VALID2}': 'VDD_BRICK2_nVALID', '~{VALID3}': 'VDD_BRICK3_nVALID',
      'EN': 'LT_EN', '~{SHDN}': 'LT_EN', 'CAS': 'LT_CAS', 'HYS': 'LT_HYS'}
for i in (1, 2, 3):
    lt[f'UV{i}'] = f'LT_UV{i}'
    lt[f'OV{i}'] = f'LT_OV{i}'
    lt[f'G{i}'] = f'LT_G{i}'
    lt[f'VS{i}'] = f'LT_VS{i}'
s.add(ref('U'), 'Power_Management:LTC4417IUF', 'LTC4417IUF', lt)
R(s, '100k', 'VDD_5V_IN', 'LT_EN')
C(s, '100n', 'LT_CAS', 'VDD_5V_IN')
R(s, '20k', 'LT_HYS', 'GND')
for i in (1, 2, 3):
    vin = f'VDD_BRICK{i}'
    R(s, '787k', vin, f'LT_UV{i}')
    R(s, '52.3k', f'LT_UV{i}', f'LT_OV{i}')
    R(s, '169k', f'LT_OV{i}', 'GND')
    # sırt sırta P-MOSFET'ler: giriş -> Qa -> VS -> Qb -> VOUT
    s.add(ref('Q'), 'Transistor_FET:AO3401A', 'AO3401A', {'G': f'LT_G{i}', 'D': vin, 'S': f'LT_VS{i}'})
    s.add(ref('Q'), 'Transistor_FET:AO3401A', 'AO3401A', {'G': f'LT_G{i}', 'D': 'VDD_5V_IN', 'S': f'LT_VS{i}'})
    C(s, '10u', vin)
    PWR_FLAG(s, vin)
for n in ('VDD_BRICK_nVALID', 'VDD_BRICK2_nVALID', 'VDD_BRICK3_nVALID'):
    R(s, '10k', n, '+3V3_FMU')

# USB, Schottky ile
s.add(ref('D'), 'Device:D_Schottky', 'PMEG3050EP', {'A': 'USB_VBUS', 'K': 'VDD_5V_IN'},
      footprint='Diode_SMD:D_SOD-128')
# 5V ana ray
s.add(ref('D'), 'Device:D_TVS', 'SMBJ6.0A', {'A1': 'GND', 'A2': 'VDD_5V_IN'}, footprint='Diode_SMD:D_SMB')
C(s, '22u', 'VDD_5V_IN')
C(s, '22u', 'VDD_5V_IN')
PWR_FLAG(s, 'VDD_5V_IN')
R(s, '10k', 'VDD_5V_IN', 'VDD_5V_SENS')
R(s, '10k', 'VDD_5V_SENS', 'GND')
C(s, '100n', 'VDD_5V_SENS')

# POWER3: 7-60 V batarya -> 5.3 V buck
s.add(ref('D'), 'Device:D_TVS', 'SMBJ58A', {'A1': 'GND', 'A2': 'VBAT3'}, footprint='Diode_SMD:D_SMB')
PWR_FLAG(s, 'VBAT3')
C(s, '4.7u/100V', 'VBAT3')
C(s, '4.7u/100V', 'VBAT3')
C(s, '100n/100V', 'VBAT3', fp=FP_C0603)   # 7–60 V giriş
s.add(ref('U'), 'Regulator_Switching:LMR36510ADDA', 'LMR36510ADDA', {'VIN': 'VBAT3', 'EN': 'BUCK_EN', 'PG': NC,
      'FB': 'BUCK_FB', 'VCC': 'BUCK_VCC', 'BOOT': 'BUCK_BOOT', 'SW': 'BUCK_SW', 'PGND': 'GND', 'PAD': 'GND'})
R(s, '100k', 'VBAT3', 'BUCK_EN')
R(s, '20k', 'BUCK_EN', 'GND')              # UVLO ~6.2 V
C(s, '1u', 'BUCK_VCC')
C(s, '100n', 'BUCK_BOOT', 'BUCK_SW')
s.add(ref('L'), 'Device:L', '22uH 2A', {'#1': 'BUCK_SW', '#2': 'VDD_BRICK3'},
      footprint='Inductor_SMD:L_Bourns_SRP7028A_7.3x6.6mm')
R(s, '100k', 'VDD_BRICK3', 'BUCK_FB')
R(s, '23.2k', 'BUCK_FB', 'GND')            # 1.0 V * (1+100/23.2) = 5.31 V
C(s, '22u', 'VDD_BRICK3')
C(s, '22u', 'VDD_BRICK3')
R(s, '200k', 'VBAT3', 'VBAT3_SENS')
R(s, '10k', 'VBAT3_SENS', 'GND')           # 1/21: 60 V -> 2.86 V
C(s, '100n', 'VBAT3_SENS')

# LDO'lar
s.add(ref('U'), 'Regulator_Linear:TLV75733PDBV', 'TLV75733PDBVR', {'IN': 'VDD_5V_IN', 'GND': 'GND',
      'EN': 'VDD_5V_IN', 'OUT': '+3V3_FMU'})
C(s, '1u', 'VDD_5V_IN')
C(s, '10u', '+3V3_FMU')
for i in (1, 2, 3, 4):
    s.add(ref('U'), 'Regulator_Linear:TLV75733PDBV', 'TPS7A2033PDBVR',
          {'IN': 'VDD_5V_IN', 'GND': 'GND', 'EN': f'SENS{i}_EN', 'OUT': f'+3V3_SENS{i}'},
          fields={'Not': 'TPS7A20 DBV pin yerleşimi TLV757 ile aynıdır'})
    C(s, '1u', 'VDD_5V_IN')
    C(s, '2.2u', f'+3V3_SENS{i}')
    R(s, '100k', f'SENS{i}_EN', 'GND')

# microSD ve DSM 3.3 V yük anahtarları
s.add(ref('U'), 'tulpar:TPS22918', 'TPS22918DBVR', {'VIN': '+3V3_FMU', 'GND': 'GND', 'ON': 'SD_PWR_EN',
      'CT': 'SD_CT', 'QOD': '+3V3_SD', 'VOUT': '+3V3_SD'})
C(s, '1n', 'SD_CT')
C(s, '4.7u', '+3V3_SD')
R(s, '100k', 'SD_PWR_EN', 'GND')
s.add(ref('U'), 'tulpar:TPS22918', 'TPS22918DBVR', {'VIN': '+3V3_FMU', 'GND': 'GND', 'ON': 'SPEKTRUM_PWR',
      'CT': 'DSM_CT', 'QOD': '+3V3_DSM', 'VOUT': '+3V3_DSM'})
C(s, '1n', 'DSM_CT')
C(s, '1u', '+3V3_DSM')
R(s, '100k', 'SPEKTRUM_PWR', 'GND')

# harici 5 V rayları (aktif-düşük EN, açık-drenaj FLG)
for net, en, oc in (('+5V_HIPOWER', 'nVDD_5V_HIPOWER_EN', 'VDD_5V_HIPOWER_nOC'),
                    ('+5V_PERIPH', 'nVDD_5V_PERIPH_EN', 'VDD_5V_PERIPH_nOC')):
    s.add(ref('U'), 'Power_Management:AP22814BW5', 'AP22814BW5-7', {'IN': 'VDD_5V_IN', 'GND': 'GND',
          '~{EN}': en, '~{FLG}': oc, 'OUT': net})
    R(s, '100k', en, '+3V3_FMU')
    R(s, '10k', oc, '+3V3_FMU')
    C(s, '22u', net)

# reset denetleyici
s.add(ref('U'), 'Power_Supervisor:TPS3808DBV', 'TPS3808G33DBVR', {'VDD': '+3V3_FMU', 'GND': 'GND',
      'SENSE': '+3V3_FMU', '~{MR}': '+3V3_FMU', 'CT': 'RST_CT', '~{RESET}': 'FMU_NRST'})
C(s, '1n', 'RST_CT')
PWR_FLAG(s, 'GND')

# ============================================================================
# Sayfa 4: IO MCU (STM32F103)
# ============================================================================
s = d.sheet('iomcu', 'IO MCU — STM32F103 (8 PWM, RC giriş, failsafe)', paper='A2')
s.note('Pin ataması ArduPilot iomcu referansı ile birebir aynıdır (iofirmware_f103_8MHz_*).')
s.note('PB2 (BOOT1) ve BOOT0 10k ile GND. PB10/PB11 (SBUS çıkışı) kullanılmıyor.')
io = {p['name']: NC for p in d.sym('MCU_ST_STM32F1:STM32F103C8Tx')[1] if re.match(r'^P[A-D]\d+$', p['name'])}
io.update({'PA2': 'IO_TO_FMU', 'PA3': 'FMU_TO_IO',
           'PA0': 'IO_PWM1', 'PA1': 'IO_PWM2', 'PB8': 'IO_PWM3', 'PB9': 'IO_PWM4',
           'PA6': 'IO_PWM5', 'PA7': 'IO_PWM6', 'PB0': 'IO_PWM7', 'PB1': 'IO_PWM8',
           'PA8': 'IO_RCIN', 'PA10': 'DSM_RX', 'PA4': 'VSERVO_SENS', 'PA5': 'RSSI_SENS',
           'PB15': 'IO_LED_AMBER_K', 'PA13': 'IO_SWDIO', 'PA14': 'IO_SWCLK',
           'PD0': 'IO_OSC_IN', 'PD1': 'IO_OSC_OUT', 'PB2': 'IO_BOOT1',
           'VDD': '+3V3_FMU', 'VSS': 'GND', 'VDDA': '+3V3_IO_A', 'VSSA': 'GND', 'VBAT': '+3V3_FMU',
           'BOOT0': 'IO_BOOT0', 'NRST': 'IO_NRST'})
s.add(ref('U'), 'MCU_ST_STM32F1:STM32F103C8Tx', 'STM32F103C8T6', io)
for _ in range(4):
    C(s, '100n', '+3V3_FMU')
C(s, '4.7u', '+3V3_FMU')
FB(s, '+3V3_FMU', '+3V3_IO_A')
PWR_FLAG(s, '+3V3_IO_A')
C(s, '1u', '+3V3_IO_A')
C(s, '10n', '+3V3_IO_A')
s.add(ref('Y'), 'Device:Crystal_GND24', '8MHz', {'#1': 'IO_OSC_IN', '#3': 'IO_OSC_OUT', '#2': 'GND', '#4': 'GND'},
      footprint='Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm', fields={'MPN': '7M-8.000MAAJ-T'})
C(s, '12p', 'IO_OSC_IN')
C(s, '12p', 'IO_OSC_OUT')
R(s, '10k', 'IO_BOOT0', 'GND')
R(s, '10k', 'IO_BOOT1', 'GND')
C(s, '100n', 'IO_NRST')
s.add(ref('D'), 'Device:LED', 'Amber', {'A': '+3V3_FMU', 'K': 'IO_LED_AMBER_A'}, footprint='LED_SMD:LED_0603_1608Metric')
R(s, '1k', 'IO_LED_AMBER_A', 'IO_LED_AMBER_K')
R(s, '30k', 'VSERVO', 'VSERVO_SENS')      # 1/4: 10.5 V -> 2.6 V
R(s, '10k', 'VSERVO_SENS', 'GND')
C(s, '100n', 'VSERVO_SENS')
R(s, '10k', 'RSSI_IN', 'RSSI_SENS')
R(s, '10k', 'RSSI_SENS', 'GND')
R(s, '1k', 'RC_IN', 'IO_RCIN')
R(s, '1k', 'RC_IN', 'FMU_RCIN')
R(s, '1k', 'DSM_DATA', 'DSM_RX')
for i in range(1, 9):
    R(s, '22', f'IO_PWM{i}', f'IO_OUT{i}')
s.add(ref('J'), 'Connector_Generic:Conn_01x05', 'IO_SWD', {'#1': '+3V3_FMU', '#2': 'IO_SWDIO', '#3': 'IO_SWCLK',
      '#4': 'IO_NRST', '#5': 'GND'}, footprint='Connector_PinHeader_1.27mm:PinHeader_1x05_P1.27mm_Vertical')

# ============================================================================
# Sayfa 5: Arayüzler — Ethernet, CAN FD, USB-C, microSD
# ============================================================================
s = d.sheet('interfaces', 'Arayüzler — Ethernet, CAN FD, USB-C, microSD', paper='A2')
s.note('LAN8742A REFCLKO modu: 25 MHz kristal, 50 MHz REF_CLK PHY tarafından üretilir (LED2/nINTSEL = 0).')
s.note('CAN transceiver: TCAN1044V (TJA1051T/3 ile pin uyumlu). 120R sonlandırma lehim köprüsü ile seçilir.')
# Ethernet PHY güç anahtarı
s.add(ref('Q'), 'Transistor_FET:AO3401A', 'AO3401A', {'G': 'PHY_PWR_nEN', 'S': '+3V3_FMU', 'D': '+3V3_ETH'})
R(s, '100k', 'PHY_PWR_nEN', '+3V3_FMU')
PWR_FLAG(s, '+3V3_ETH')
s.add(ref('U'), 'Interface_Ethernet:LAN8742A', 'LAN8742AI-CZ', {
    'VDD1A': '+3V3_ETH', 'VDD2A': '+3V3_ETH', 'VDDIO': '+3V3_ETH', 'VDDCR': 'ETH_VDDCR', 'VSS': 'GND',
    'RXER/PHYAD0': 'ETH_PHYAD0', 'CRS_DV/MODE2': 'ETH_RMII_CRS_DV', 'MDIO': 'ETH_MDIO', 'MDC': 'ETH_MDC',
    '~{INT}/REFCLKO': 'ETH_RMII_REF_CLK', '~{RST}': 'ETH_nRST', 'TXEN': 'ETH_RMII_TX_EN',
    'TXD0': 'ETH_RMII_TXD0', 'TXD1': 'ETH_RMII_TXD1', 'RXD0/MODE0': 'ETH_RMII_RXD0', 'RXD1/MODE1': 'ETH_RMII_RXD1',
    'LED2/~{INTSEL}': 'ETH_nINTSEL', 'LED1/REGOFF': 'ETH_REGOFF', 'XTAL1/CLKIN': 'ETH_XI', 'XTAL2': 'ETH_XO',
    'TXP': 'ETH_TXP', 'TXN': 'ETH_TXN', 'RXP': 'ETH_RXP', 'RXN': 'ETH_RXN', 'RBIAS': 'ETH_RBIAS'})
for _ in range(3):
    C(s, '100n', '+3V3_ETH')
C(s, '4.7u', '+3V3_ETH')
PWR_FLAG(s, 'ETH_VDDCR')   # PHY dahili 1.2 V regülatörü
C(s, '1u', 'ETH_VDDCR')
C(s, '470n', 'ETH_VDDCR')
R(s, '12.1k', 'ETH_RBIAS', 'GND')
R(s, '10k', 'ETH_PHYAD0', 'GND')          # PHY adresi 0
R(s, '10k', 'ETH_nINTSEL', 'GND')         # REFCLKO modu
R(s, '10k', 'ETH_REGOFF', 'GND')          # dahili 1.2 V regülatör açık
for n in ('ETH_RMII_RXD0', 'ETH_RMII_RXD1', 'ETH_RMII_CRS_DV'):
    R(s, '10k', n, '+3V3_ETH')            # MODE[2:0] = 111
R(s, '1.5k', 'ETH_MDIO', '+3V3_ETH')
R(s, '10k', 'ETH_nRST', '+3V3_ETH')
C(s, '1u', 'ETH_nRST')
s.add(ref('Y'), 'Device:Crystal_GND24', '25MHz', {'#1': 'ETH_XI', '#3': 'ETH_XO', '#2': 'GND', '#4': 'GND'},
      footprint='Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm', fields={'MPN': '7M-25.000MAAJ-T'})
C(s, '15p', 'ETH_XI')
C(s, '15p', 'ETH_XO')
for n in ('ETH_TXP', 'ETH_TXN', 'ETH_RXP', 'ETH_RXN'):
    R(s, '49.9', n, 'ETH_CT')
FB(s, '+3V3_ETH', 'ETH_CT')
C(s, '100n', 'ETH_CT')
s.add(ref('T'), 'tulpar:HX1188NL', 'HX1188NL', {'TD+': 'ETH_TXP', 'TD-': 'ETH_TXN', 'TCT': 'ETH_CT',
      'RD+': 'ETH_RXP', 'RD-': 'ETH_RXN', 'RCT': 'ETH_CT', 'TX+': 'ETH_LINE_TX_P', 'TX-': 'ETH_LINE_TX_N',
      'RX+': 'ETH_LINE_RX_P', 'RX-': 'ETH_LINE_RX_N', 'TXCT': 'ETH_BS1', 'RXCT': 'ETH_BS2'})
R(s, '75', 'ETH_BS1', 'ETH_BS')           # Bob Smith sonlandırma
R(s, '75', 'ETH_BS2', 'ETH_BS')
C(s, '1n/2kV', 'ETH_BS')

# CAN FD
for i in (1, 2):
    s.add(ref('U'), 'Interface_CAN_LIN:TJA1051T-3', 'TCAN1044VDRBRQ1', {
        'TXD': f'CAN{i}_TXD', 'RXD': f'CAN{i}_RXD', 'VCC': 'VDD_5V_IN', 'VIO': '+3V3_FMU', 'GND': 'GND',
        'S': f'CAN{i}_STB', 'CANH': f'CAN{i}_H', 'CANL': f'CAN{i}_L'},
        footprint='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
    C(s, '100n', 'VDD_5V_IN')
    C(s, '100n', '+3V3_FMU')
    R(s, '10k', f'CAN{i}_STB', 'GND')
    s.add(ref('D'), 'Power_Protection:NUP2105L', 'NUP2105L', {'#1': f'CAN{i}_H', '#2': f'CAN{i}_L', 'A': 'GND'})
    R(s, '60.4', f'CAN{i}_H', f'CAN{i}_TERM')
    s.add(ref('JP'), 'Jumper:SolderJumper_2_Open', f'CAN{i}_TERM', {'A': f'CAN{i}_TERM', 'B': f'CAN{i}_TERM2'},
          footprint='Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm')
    R(s, '60.4', f'CAN{i}_TERM2', f'CAN{i}_L')
    C(s, '4.7n', f'CAN{i}_TERM')

# USB-C
s.add(ref('J'), 'Connector:USB_C_Receptacle_USB2.0_16P', 'USB-C', {'VBUS': 'USB_VBUS', 'GND': 'GND', 'SHIELD': 'GND',
      'CC1': 'USB_CC1', 'CC2': 'USB_CC2', 'D+': 'USB_CONN_DP', 'D-': 'USB_CONN_DM', 'SBU1': NC, 'SBU2': NC},
      footprint='Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal')
R(s, '5.1k', 'USB_CC1', 'GND')
R(s, '5.1k', 'USB_CC2', 'GND')
R(s, '22', 'USB_CONN_DP', 'USB_DP')
R(s, '22', 'USB_CONN_DM', 'USB_DM')
ESD4(s, ['USB_CONN_DP', 'USB_CONN_DM', 'USB_VBUS_SENS', NC])
PWR_FLAG(s, 'USB_VBUS')
R(s, '22k', 'USB_VBUS', 'USB_VBUS_SENS')
R(s, '33k', 'USB_VBUS_SENS', 'GND')

# microSD
s.add(ref('J'), 'Connector:Micro_SD_Card', 'microSD', {'DAT2': 'SD_D2', 'DAT3/CD': 'SD_D3', 'CMD': 'SD_CMD',
      'VDD': '+3V3_SD', 'CLK': 'SD_CLK_CONN', 'VSS': 'GND', 'DAT0': 'SD_D0', 'DAT1': 'SD_D1', 'SHIELD': 'GND'},
      footprint='Connector_Card:microSD_HC_Hirose_DM3D-SF')
R(s, '22', 'SD_CLK', 'SD_CLK_CONN')
for n in ('SD_CMD', 'SD_D0', 'SD_D1', 'SD_D2', 'SD_D3'):
    R(s, '47k', n, '+3V3_SD')
C(s, '100n', '+3V3_SD')

# ============================================================================
# Sayfa 6: Konnektörler
# ============================================================================
s = d.sheet('connectors', 'Konnektörler — Pixhawk DS-009 uyumlu JST-GH', paper='A1')
s.note('Pin 1 her konnektörde 5 V (veya giriş gerilimi). Harici sinyaller TPD4E05U06 ile ESD korumalıdır.')
GH(s, 'POWER1', ['VDD_BRICK1', 'VDD_BRICK1', 'I2C2_SCL', 'I2C2_SDA', 'GND', 'GND'])
GH(s, 'POWER2', ['VDD_BRICK2', 'VDD_BRICK2', 'I2C2_SCL', 'I2C2_SDA', 'GND', 'GND'])
ESD4(s, ['I2C2_SCL', 'I2C2_SDA'])
s.add(ref('J'), 'Connector_Generic:Conn_01x02', 'POWER3 (XT30)', {'#1': 'VBAT3', '#2': 'GND'},
      footprint='Connector_AMASS:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal')
for name, rail, u in (('TELEM1', '+5V_HIPOWER', 'TELEM1'), ('TELEM2', '+5V_PERIPH', 'TELEM2'),
                      ('TELEM3', '+5V_PERIPH', 'TELEM3')):
    GH(s, name, [rail, f'{u}_TX', f'{u}_RX', f'{u}_CTS', f'{u}_RTS', 'GND'])
    ESD4(s, [f'{u}_TX', f'{u}_RX', f'{u}_CTS', f'{u}_RTS'])
GH(s, 'GPS1', ['+5V_HIPOWER', 'GPS1_TX', 'GPS1_RX', 'GPS1_SCL', 'GPS1_SDA', 'SAFETY_IN', 'LED_SAFETY',
               '+3V3_FMU', 'BUZZER', 'GND'])
ESD4(s, ['GPS1_TX', 'GPS1_RX', 'GPS1_SCL', 'GPS1_SDA'])
ESD4(s, ['SAFETY_IN', 'LED_SAFETY', 'BUZZER'])
R(s, '2.2k', 'GPS1_SCL', '+3V3_FMU')
R(s, '2.2k', 'GPS1_SDA', '+3V3_FMU')
GH(s, 'GPS2', ['+5V_PERIPH', 'GPS2_TX', 'GPS2_RX', 'I2C3_SCL', 'I2C3_SDA', 'GND'])
ESD4(s, ['GPS2_TX', 'GPS2_RX', 'I2C3_SCL', 'I2C3_SDA'])
R(s, '2.2k', 'I2C3_SCL', '+3V3_FMU')
R(s, '2.2k', 'I2C3_SDA', '+3V3_FMU')
GH(s, 'I2C', ['+5V_PERIPH', 'I2C3_SCL', 'I2C3_SDA', 'GND'])
GH(s, 'SERIAL6', ['+5V_PERIPH', 'SER6_TX', 'SER6_RX', 'GND'])
GH(s, 'CAN1', ['+5V_HIPOWER', 'CAN1_H', 'CAN1_L', 'GND'])
GH(s, 'CAN2', ['+5V_PERIPH', 'CAN2_H', 'CAN2_L', 'GND'])
GH(s, 'ETH', ['ETH_LINE_TX_P', 'ETH_LINE_TX_N', 'ETH_LINE_RX_P', 'ETH_LINE_RX_N'])
GH(s, 'ADC', ['+5V_PERIPH', 'ADC_3V3', 'ADC_6V6', 'FMU_CAP1', 'nARMED', 'GND'])
ESD4(s, ['SER6_TX', 'SER6_RX', 'ADC_3V3', 'ADC_6V6'])
R(s, '1k', 'ADC_3V3', 'ADC_3V3_PROT')
C(s, '10n', 'ADC_3V3_PROT')
R(s, '10k', 'ADC_6V6', 'ADC_6V6_DIV')
R(s, '10k', 'ADC_6V6_DIV', 'GND')
C(s, '10n', 'ADC_6V6_DIV')
GH(s, 'SPI', ['+5V_PERIPH', 'EXT_SPI_SCK', 'EXT_SPI_MISO', 'EXT_SPI_MOSI', 'EXT_SPI_CS', 'EXT_SPI_DRDY', 'GND'])
ESD4(s, ['EXT_SPI_SCK', 'EXT_SPI_MISO', 'EXT_SPI_MOSI', 'EXT_SPI_CS'])
GH(s, 'FMU PWM', ['VSERVO'] + [f'FMU_PWM{i}' for i in range(1, 9)] + ['GND'])
s.add(ref('J'), 'Connector_Generic:Conn_02x08_Top_Bottom', 'IO PWM sinyal/GND',
      {**{f'#{i}': f'IO_OUT{i}' for i in range(1, 9)}, **{f'#{i + 8}': 'GND' for i in range(1, 9)}},
      footprint='Connector_PinHeader_2.54mm:PinHeader_2x08_P2.54mm_Vertical')
s.add(ref('J'), 'Connector_Generic:Conn_01x08', 'IO PWM servo rayı', {f'#{i}': 'VSERVO' for i in range(1, 9)},
      footprint='Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical')
s.add(ref('D'), 'Device:D_TVS', 'SMBJ12A', {'A1': 'GND', 'A2': 'VSERVO'}, footprint='Diode_SMD:D_SMB')
PWR_FLAG(s, 'VSERVO')
GH(s, 'RC IN', ['+5V_PERIPH', 'RC_IN', 'RSSI_IN', 'GND'])
s.add(ref('J'), 'Connector_Generic:Conn_01x03', 'DSM', {'#1': '+3V3_DSM', '#2': 'DSM_DATA', '#3': 'GND'},
      footprint='Connector_JST:JST_GH_SM03B-GHS-TB_1x03-1MP_P1.25mm_Horizontal')
ESD4(s, ['RC_IN', 'RSSI_IN', 'DSM_DATA'])
GH(s, 'DEBUG', ['+3V3_FMU', 'DEBUG_TX', 'DEBUG_RX', 'FMU_SWDIO', 'FMU_SWCLK', 'GND'])
TP(s, 'FMU_NRST')
# kart üstü buzzer
s.add(ref('Q'), 'Transistor_FET:AO3400A', 'AO3400A', {'G': 'BUZZER', 'S': 'GND', 'D': 'BUZZER_K'})
s.add(ref('BZ'), 'Device:Buzzer', 'CMT-8530S-SMT', {'+': 'VDD_5V_IN', '-': 'BUZZER_K'},
      footprint='Buzzer_Beeper:MagneticBuzzer_CUI_CMT-8504-100-SMT')
s.add(ref('D'), 'Device:D_Schottky', 'BAT54', {'A': 'BUZZER_K', 'K': 'VDD_5V_IN'},
      footprint='Package_TO_SOT_SMD:SOT-23')
R(s, '100k', 'BUZZER', 'GND')

# ----------------------------------------------------------------------------
d.build(OUT)

# kütüphane, proje dosyaları
open(os.path.join(OUT, 'tulpar.kicad_sym'), 'w', encoding='utf-8').write(CUSTOM_LIB)
open(os.path.join(OUT, 'sym-lib-table'), 'w').write(
    '(sym_lib_table\n  (lib (name "tulpar")(type "KiCad")(uri "${KIPRJMOD}/tulpar.kicad_sym")(options "")'
    '(descr "TULPAR özel semboller"))\n)\n')
open(os.path.join(OUT, 'fp-lib-table'), 'w').write(
    '(fp_lib_table\n  (lib (name "tulpar")(type "KiCad")(uri "${KIPRJMOD}/tulpar.pretty")(options "")'
    '(descr "TULPAR özel footprintler"))\n)\n')
if not os.path.exists(os.path.join(OUT, 'tulpar.kicad_pro')):
    json.dump({'meta': {'filename': 'tulpar.kicad_pro', 'version': 1}}, open(os.path.join(OUT, 'tulpar.kicad_pro'), 'w'),
              indent=2)

with open(os.path.join(OUT, 'pin_report.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['sayfa', 'ref', 'pin', 'pin_adi', 'ag'])
    for row in d.pin_report:
        w.writerow([*row[:4], row[4] if row[4] is not None else 'NC'])

json.dump({'power_flags': sorted(set(d.power_flags)),
           'nc_pins': sorted(f'{r}:{n}' for r, n in d.nc_pins),
           'verify': [{'part': p['name'], 'note': p['verify']} for p in custom_symbols.PARTS if p['verify']],
           'fmu_expected': {pin: fmu_net(label, func, rest) for pin, label, func, rest in HWDEF_PINS}},
          open(os.path.join(OUT, 'design.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

n_parts = sum(len([p for p in s.parts if not p.ref.startswith('#')]) for s in d.sheets)
print(f'{len(d.sheets)} sayfa, {n_parts} bileşen, {len(d.pin_report)} pin, '
      f'{len(d.global_nets)} sayfalar arası ağ -> {os.path.relpath(OUT, ROOT)}')

# şematikten tam BOM (aynı değer + footprint gruplanır)
groups = defaultdict(list)
for sh in d.sheets:
    for p in sh.parts:
        if p.ref.startswith('#'):
            continue
        fp = p.footprint if p.footprint is not None else ''
        if not fp:
            from sexpr import prop_value
            fp = prop_value(d.sym(p.lib_id)[2], 'Footprint')
        groups[(p.value, fp, p.lib_id)].append(p.ref)


def _refkey(r):
    m = re.match(r'([A-Z#]+)(\d+)', r)
    return (m.group(1), int(m.group(2)))


with open(os.path.join(OUT, 'bom_sematik.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['Adet', 'Deger', 'Footprint', 'Sembol', 'Referanslar'])
    for (val, fp, lib), refs in sorted(groups.items(), key=lambda kv: _refkey(sorted(kv[1], key=_refkey)[0])):
        refs = sorted(refs, key=_refkey)
        w.writerow([len(refs), val, fp, lib, ' '.join(refs)])
print(f'BOM: {len(groups)} kalem -> hardware/kicad/bom_sematik.csv')
