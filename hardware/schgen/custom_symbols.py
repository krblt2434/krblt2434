"""KiCad 7 kütüphanesinde bulunmayan parçalar için özel semboller.

Her parçanın `verify` alanı, pin numaralarının üretim öncesi üretici datasheet'i
ile karşılaştırılması gerekip gerekmediğini belirtir. Liste
docs/08-sematik.md içinde "Doğrulama listesi" olarak yayınlanır.
"""
from sexpr import q, fmt

PI, PO, IN, OUT, BI, PAS, OC, NC = ('power_in', 'power_out', 'input', 'output',
                                     'bidirectional', 'passive', 'open_collector', 'no_connect')
TRI = 'tri_state'

# (isim, referans öneki, footprint, açıklama, sol pinler, sağ pinler, doğrulama notu)
# pin: (numara, isim, elektriksel tip)
PARTS = [
    # Pinler ve ped ölçüleri ICM-45686 datasheet DS-000489 r1.1 tablo 10 / şekil 4 / bölüm 10.2
    # ile karşılaştırıldı: aynı. RESV (2, 3, 7, 10, 11) boşta bırakılabilir.
    dict(name='ICM-45686', ref='U', fp='Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y',
         desc='6 eksen IMU, SPI/I2C/I3C, LGA-14 2.5x3 mm',
         left=[('8', 'VDD', PI), ('5', 'VDDIO', PI), ('12', 'AP_CS', IN), ('13', 'AP_SCLK', IN),
               ('14', 'AP_SDIO', BI), ('1', 'AP_SDO', TRI)],
         right=[('4', 'INT1', OUT), ('9', 'INT2/FSYNC/CLKIN', BI), ('2', 'RESV2', NC), ('3', 'RESV3', NC),
                ('7', 'RESV7', NC), ('10', 'RESV10', NC), ('11', 'RESV11', NC), ('6', 'GND', PI)],
         verify=''),
    # Pinler KiCad resmi IIM-42652 sembolüyle (aynı kalıp, DS-000440) karşılaştırıldı: pin 7 GND.
    dict(name='ICM-42688-P', ref='U', fp='Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y',
         desc='6 eksen IMU, SPI/I2C, LGA-14 2.5x3 mm',
         left=[('8', 'VDD', PI), ('5', 'VDDIO', PI), ('12', 'AP_CS', IN), ('13', 'AP_SCL/AP_SCLK', IN),
               ('14', 'AP_SDA/AP_SDIO', BI), ('1', 'AP_SDO/AP_AD0', TRI)],
         right=[('4', 'INT1', OUT), ('9', 'INT2/FSYNC/CLKIN', BI), ('2', 'RESV2', NC), ('3', 'RESV3', NC),
                ('7', 'GND', PI), ('10', 'RESV10', NC), ('11', 'RESV11', NC), ('6', 'GND', PI)],
         verify=''),
    # Pinler ve ayak izi KiCad resmi BMI088 sembolü/ayak iziyle aynı: pin 2 de GNDA'dır.
    dict(name='BMI088', ref='U', fp='tulpar:Bosch_LGA-16_4.5x3mm_P0.5mm_ClockwisePinNumbering',
         desc='Titreşime dayanıklı 6 eksen IMU (ayrı ivme ve jiro kalıbı), LGA-16',
         left=[('3', 'VDD', PI), ('11', 'VDDIO', PI), ('7', 'PS', IN), ('8', 'SCK', IN), ('9', 'SDI', IN),
               ('15', 'SDO1', TRI), ('10', 'SDO2', TRI), ('14', 'CSB1', IN), ('5', 'CSB2', IN)],
         right=[('16', 'INT1', OUT), ('1', 'INT2', OUT), ('12', 'INT3', OUT), ('13', 'INT4', OUT),
                ('2', 'GNDA', PI), ('4', 'GNDA', PI), ('6', 'GNDIO', PI)],
         verify=''),
    # DS-000416 tablo 18 / şekil 9.
    dict(name='ICP-20100', ref='U', fp='tulpar:TDK_LGA-10_2x2mm_P0.5mm',
         desc='Yüksek hassasiyetli barometre, I2C/I3C/SPI, LGA-10 2x2 mm',
         left=[('5', 'VDD', PI), ('10', 'VDDIO', PI), ('2', 'SCL', IN), ('4', 'SDA/SDIO/SDI', BI),
               ('1', 'CSB', IN), ('6', 'SDO/AD0', BI)],
         right=[('7', 'INT', OUT), ('8', 'RESV', PI), ('9', 'RESV', PI), ('3', 'VSS', PI)],
         verify=''),
    # BST-BMP581-DS004 tablo 28 / şekil 30.
    dict(name='BMP581', ref='U', fp='tulpar:Bosch_LGA-10_2x2mm_P0.5mm',
         desc='Barometre, I2C/I3C/SPI, LGA-10 2x2 mm',
         left=[('10', 'VDD', PI), ('1', 'VDDIO', PI), ('2', 'SCK', IN), ('4', 'SDI', BI), ('5', 'SDO', BI),
               ('6', 'CSB', IN)],
         right=[('7', 'INT', OUT), ('3', 'VSS', PI), ('8', 'VSS', PI), ('9', 'VSS', PI)],
         verify=''),
    # PNI RM3100 kılavuzu (Doc 1017252 r06) tablo 4-1, şekil 4-2. Kılavuzda pin 3 ve 28'in
    # adres biti adlandırması tabloda ve metinde ters; tasarımda ikisi de GND (adres 0x20).
    dict(name='RM3100_MagI2C', ref='U', fp='tulpar:PNI_MagI2C_MLF-28_4x4mm_P0.4mm',
         desc='PNI MagI2C (pn 13156) RM3100 sürücü ASIC, MLF-28 4x4 mm',
         left=[('4', 'AVDD', PI), ('14', 'DVDD', PI), ('26', 'DVDD', PI), ('22', 'I2CEN', IN),
               ('27', 'SCLK/SCL', IN), ('1', 'MOSI/SDA', BI), ('3', 'SSN/SA0', IN), ('28', 'MISO/SA1', BI),
               ('23', 'DRDY', OUT), ('25', 'REXT', PAS), ('2', 'RES', PAS), ('20', 'RES', PAS),
               ('21', 'NC', NC), ('24', 'NC', NC), ('5', 'AVSS', PI), ('19', 'DVSS', PI)],
         right=[('15', 'XDRVP', OUT), ('16', 'XINP', IN), ('17', 'XINN', IN), ('18', 'XDRVN', OUT),
                ('10', 'YDRVP', OUT), ('11', 'YINP', IN), ('12', 'YINN', IN), ('13', 'YDRVN', OUT),
                ('6', 'ZDRVP', OUT), ('7', 'ZINP', IN), ('8', 'ZINN', IN), ('9', 'ZDRVN', OUT)],
         verify=''),
    dict(name='Sen-XY-f', ref='L', fp='tulpar:PNI_Sen-XY-f',
         desc='PNI Sen-XY-f (pn 13104) manyeto-endüktif bobin, X/Y ekseni',
         left=[('1', 'DRVP', PAS)], right=[('2', 'DRVN', PAS)], verify=''),
    dict(name='Sen-Z-f', ref='L', fp='tulpar:PNI_Sen-Z-f',
         desc='PNI Sen-Z-f (pn 13101) manyeto-endüktif bobin, Z ekseni; pin 1 kutup işareti tarafı',
         left=[('1', 'DRVN', PAS)], right=[('2', 'DRVP', PAS)], verify=''),
    dict(name='FM25V02A', ref='U', fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
         desc='256 Kbit SPI F-RAM, SOIC-8',
         left=[('8', 'VDD', PI), ('1', '~{S}', IN), ('6', 'C', IN), ('5', 'D', IN), ('2', 'Q', TRI)],
         right=[('3', '~{W}', IN), ('7', '~{HOLD}', IN), ('4', 'VSS', PI)],
         verify=''),
    # Pinler KiCad resmi TPS22917DBV sembolüyle (aynı aile, aynı DBV pin dizilimi) aynı.
    dict(name='TPS22918', ref='U', fp='Package_TO_SOT_SMD:SOT-23-6',
         desc='5.5 V 2 A yük anahtarı, SOT-23-6',
         left=[('1', 'VIN', PI), ('3', 'ON', IN), ('5', 'CT', PAS), ('2', 'GND', PI)],
         right=[('6', 'VOUT', PO), ('4', 'QOD', PAS)],
         verify=''),
    # Pinler Pulse HX1188NL datasheet rev H şeması ile aynı; ayak izi önerilen kara deseninden.
    dict(name='HX1188NL', ref='T', fp='tulpar:Pulse_HX1188NL',
         desc='10/100BASE-TX tekli port manyetik (1:1)',
         left=[('1', 'TD+', PAS), ('2', 'TCT', PAS), ('3', 'TD-', PAS), ('6', 'RD+', PAS), ('7', 'RCT', PAS),
               ('8', 'RD-', PAS)],
         right=[('16', 'TX+', PAS), ('15', 'TXCT', PAS), ('14', 'TX-', PAS), ('11', 'RX+', PAS),
                ('10', 'RXCT', PAS), ('9', 'RX-', PAS)],
         verify=''),
]


def symbol_block(p):
    """Bir özel parça için .kicad_sym 'symbol' bloğu üretir."""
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
