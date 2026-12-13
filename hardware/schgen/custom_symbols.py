"""Custom symbols for parts that are not in the KiCad 7 library.

Each part's `verify` field states whether its pin numbers still need to be
checked against the manufacturer datasheet before production. The list is
published in docs/08-schematic.md as the "verification list".
"""
from sexpr import q, fmt

PI, PO, IN, OUT, BI, PAS, OC, NC = ('power_in', 'power_out', 'input', 'output',
                                     'bidirectional', 'passive', 'open_collector', 'no_connect')
TRI = 'tri_state'

# (name, reference prefix, footprint, description, left pins, right pins, verification note)
# pin: (number, name, electrical type)
PARTS = [
    # Pins and pad dimensions checked against ICM-45686 datasheet DS-000489 r1.1 table 10 /
    # fig. 4 / section 10.2: identical. RESV (2, 3, 7, 10, 11) may be left open.
    dict(name='ICM-45686', ref='U', fp='Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y',
         desc='6-axis IMU, SPI/I2C/I3C, LGA-14 2.5x3 mm',
         left=[('8', 'VDD', PI), ('5', 'VDDIO', PI), ('12', 'AP_CS', IN), ('13', 'AP_SCLK', IN),
               ('14', 'AP_SDIO', BI), ('1', 'AP_SDO', TRI)],
         right=[('4', 'INT1', OUT), ('9', 'INT2/FSYNC/CLKIN', BI), ('2', 'RESV2', NC), ('3', 'RESV3', NC),
                ('7', 'RESV7', NC), ('10', 'RESV10', NC), ('11', 'RESV11', NC), ('6', 'GND', PI)],
         verify=''),
    # Pins checked against the official KiCad IIM-42652 symbol (same die, DS-000440): pin 7 is GND.
    dict(name='ICM-42688-P', ref='U', fp='Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y',
         desc='6-axis IMU, SPI/I2C, LGA-14 2.5x3 mm',
         left=[('8', 'VDD', PI), ('5', 'VDDIO', PI), ('12', 'AP_CS', IN), ('13', 'AP_SCL/AP_SCLK', IN),
               ('14', 'AP_SDA/AP_SDIO', BI), ('1', 'AP_SDO/AP_AD0', TRI)],
         right=[('4', 'INT1', OUT), ('9', 'INT2/FSYNC/CLKIN', BI), ('2', 'RESV2', NC), ('3', 'RESV3', NC),
                ('7', 'GND', PI), ('10', 'RESV10', NC), ('11', 'RESV11', NC), ('6', 'GND', PI)],
         verify=''),
    # Pins and footprint identical to the official KiCad BMI088 symbol/footprint: pin 2 is also GNDA.
    dict(name='BMI088', ref='U', fp='tulpar:Bosch_LGA-16_4.5x3mm_P0.5mm_ClockwisePinNumbering',
         desc='Vibration-robust 6-axis IMU (separate accel and gyro dies), LGA-16',
         left=[('3', 'VDD', PI), ('11', 'VDDIO', PI), ('7', 'PS', IN), ('8', 'SCK', IN), ('9', 'SDI', IN),
               ('15', 'SDO1', TRI), ('10', 'SDO2', TRI), ('14', 'CSB1', IN), ('5', 'CSB2', IN)],
         right=[('16', 'INT1', OUT), ('1', 'INT2', OUT), ('12', 'INT3', OUT), ('13', 'INT4', OUT),
                ('2', 'GNDA', PI), ('4', 'GNDA', PI), ('6', 'GNDIO', PI)],
         verify=''),
    # DS-000416 table 18 / fig. 9.
    dict(name='ICP-20100', ref='U', fp='tulpar:TDK_LGA-10_2x2mm_P0.5mm',
         desc='High-accuracy barometer, I2C/I3C/SPI, LGA-10 2x2 mm',
         left=[('5', 'VDD', PI), ('10', 'VDDIO', PI), ('2', 'SCL', IN), ('4', 'SDA/SDIO/SDI', BI),
               ('1', 'CSB', IN), ('6', 'SDO/AD0', BI)],
         right=[('7', 'INT', OUT), ('8', 'RESV', PI), ('9', 'RESV', PI), ('3', 'VSS', PI)],
         verify=''),
    # BST-BMP581-DS004 table 28 / fig. 30.
    dict(name='BMP581', ref='U', fp='tulpar:Bosch_LGA-10_2x2mm_P0.5mm',
         desc='Barometer, I2C/I3C/SPI, LGA-10 2x2 mm',
         left=[('10', 'VDD', PI), ('1', 'VDDIO', PI), ('2', 'SCK', IN), ('4', 'SDI', BI), ('5', 'SDO', BI),
               ('6', 'CSB', IN)],
         right=[('7', 'INT', OUT), ('3', 'VSS', PI), ('8', 'VSS', PI), ('9', 'VSS', PI)],
         verify=''),
    # PNI RM3100 manual (Doc 1017252 r06) table 4-1, fig. 4-2. The manual swaps the address bit
    # names of pins 3 and 28 between table and text; both are GND here (address 0x20).
    dict(name='RM3100_MagI2C', ref='U', fp='tulpar:PNI_MagI2C_MLF-28_4x4mm_P0.4mm',
         desc='PNI MagI2C (pn 13156) RM3100 driver ASIC, MLF-28 4x4 mm',
         left=[('4', 'AVDD', PI), ('14', 'DVDD', PI), ('26', 'DVDD', PI), ('22', 'I2CEN', IN),
               ('27', 'SCLK/SCL', IN), ('1', 'MOSI/SDA', BI), ('3', 'SSN/SA0', IN), ('28', 'MISO/SA1', BI),
               ('23', 'DRDY', OUT), ('25', 'REXT', PAS), ('2', 'RES', PAS), ('20', 'RES', PAS),
               ('21', 'NC', NC), ('24', 'NC', NC), ('5', 'AVSS', PI), ('19', 'DVSS', PI)],
         right=[('15', 'XDRVP', OUT), ('16', 'XINP', IN), ('17', 'XINN', IN), ('18', 'XDRVN', OUT),
                ('10', 'YDRVP', OUT), ('11', 'YINP', IN), ('12', 'YINN', IN), ('13', 'YDRVN', OUT),
                ('6', 'ZDRVP', OUT), ('7', 'ZINP', IN), ('8', 'ZINN', IN), ('9', 'ZDRVN', OUT)],
         verify=''),
    dict(name='Sen-XY-f', ref='L', fp='tulpar:PNI_Sen-XY-f',
         desc='PNI Sen-XY-f (pn 13104) magneto-inductive coil, X/Y axis',
         left=[('1', 'DRVP', PAS)], right=[('2', 'DRVN', PAS)], verify=''),
    dict(name='Sen-Z-f', ref='L', fp='tulpar:PNI_Sen-Z-f',
         desc='PNI Sen-Z-f (pn 13101) magneto-inductive coil, Z axis; pin 1 is the polarity mark side',
         left=[('1', 'DRVN', PAS)], right=[('2', 'DRVP', PAS)], verify=''),
    dict(name='FM25V02A', ref='U', fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
         desc='256 Kbit SPI F-RAM, SOIC-8',
         left=[('8', 'VDD', PI), ('1', '~{S}', IN), ('6', 'C', IN), ('5', 'D', IN), ('2', 'Q', TRI)],
         right=[('3', '~{W}', IN), ('7', '~{HOLD}', IN), ('4', 'VSS', PI)],
         verify=''),
    # Pins identical to the official KiCad TPS22917DBV symbol (same family, same DBV pinout).
    dict(name='TPS22918', ref='U', fp='Package_TO_SOT_SMD:SOT-23-6',
         desc='5.5 V 2 A load switch, SOT-23-6',
         left=[('1', 'VIN', PI), ('3', 'ON', IN), ('5', 'CT', PAS), ('2', 'GND', PI)],
         right=[('6', 'VOUT', PO), ('4', 'QOD', PAS)],
         verify=''),
    # Pins identical to the Pulse HX1188NL datasheet rev H schematic; footprint from its suggested land pattern.
    dict(name='HX1188NL', ref='T', fp='tulpar:Pulse_HX1188NL',
         desc='10/100BASE-TX single-port magnetics (1:1)',
         left=[('1', 'TD+', PAS), ('2', 'TCT', PAS), ('3', 'TD-', PAS), ('6', 'RD+', PAS), ('7', 'RCT', PAS),
               ('8', 'RD-', PAS)],
         right=[('16', 'TX+', PAS), ('15', 'TXCT', PAS), ('14', 'TX-', PAS), ('11', 'RX+', PAS),
                ('10', 'RXCT', PAS), ('9', 'RX-', PAS)],
         verify=''),
]


def symbol_block(p):
    """Generates the .kicad_sym 'symbol' block for one custom part."""
    n = p['name']
    left, right = p['left'], p['right']
    rows = max(len(left), len(right))
    longest = max(len(x[1]) for x in left + right)
    half_w = max(7.62, round((longest * 1.27 * 2 + 5.08) / 2.54) * 2.54 / 2)
    half_w = round(half_w / 2.54) * 2.54
    top = (rows - 1) * 2.54 / 2 + 2.54
    top = round(top / 2.54) * 2.54
    bot = top - (rows + 1) * 2.54
    plen = 2.54
    L = []
    L.append(f'  (symbol {q(n)} (in_bom yes) (on_board yes)')
    L.append(f'    (property "Reference" {q(p["ref"])} (at 0 {fmt(top + 1.27)} 0) (effects (font (size 1.27 1.27))))')
    L.append(f'    (property "Value" {q(n)} (at 0 {fmt(bot - 1.27)} 0) (effects (font (size 1.27 1.27))))')
    L.append(f'    (property "Footprint" {q(p["fp"])} (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
    L.append('    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
    L.append(f'    (property "ki_description" {q(p["desc"])} (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
    L.append(f'    (symbol "{n}_0_1"')
    L.append(f'      (rectangle (start {fmt(-half_w)} {fmt(top)}) (end {fmt(half_w)} {fmt(bot)})'
             ' (stroke (width 0.254) (type default)) (fill (type background)))')
    L.append('    )')
    L.append(f'    (symbol "{n}_1_1"')
    for side, pins in (('L', left), ('R', right)):
        for i, (num, name, et) in enumerate(pins):
            y = top - 2.54 * (i + 1)
            if side == 'L':
                x, ang = -half_w - plen, 0
            else:
                x, ang = half_w + plen, 180
            L.append(f'      (pin {et} line (at {fmt(x)} {fmt(y)} {ang}) (length {fmt(plen)})'
                     f' (name {q(name)} (effects (font (size 1.27 1.27))))'
                     f' (number {q(num)} (effects (font (size 1.27 1.27)))))')
    L.append('    )')
    L.append('  )')
    return '\n'.join(L)


def library_text():
    body = '\n'.join(symbol_block(p) for p in PARTS)
    return f'(kicad_symbol_lib (version 20220914) (generator tulpar_schgen)\n{body}\n)\n'
