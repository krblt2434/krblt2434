"""Generator for the TULPAR project footprint library (hardware/kicad/tulpar.pretty).

Packages not found in the KiCad 7 library. Pad sizes follow IPC-7351 nominal
density; pad numbering and dimensions are taken from the manufacturer datasheets; each
footprint's description names the source figure.
"""
import os


def _pad2(num, x, y, w, h, layers='"F.Cu" "F.Paste" "F.Mask"', extra=''):
    return (f'  (pad "{num}" smd roundrect (at {x:.4f} {y:.4f}) (size {w:.3f} {h:.3f})'
            f' (layers {layers}) (roundrect_rratio 0.25){extra})')


def _fp2(name, descr, pads, body, court, pin1, text_y=None, attr='smd'):
    """Footprint with separate body and courtyard sizes; pin1: marker dot position."""
    bw, bh = body[0] / 2, body[1] / 2
    cw, ch = court[0] / 2, court[1] / 2
    ty = text_y if text_y is not None else ch + 0.7
    lines = [
        f'(footprint "{name}" (version 20221018) (generator tulpar_pcbgen) (layer "F.Cu")',
        f'  (descr "{descr}")',
        f'  (attr {attr})',
        f'  (fp_text reference "REF**" (at 0 {-ty:.2f}) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        f'  (fp_text value "{name}" (at 0 {ty:.2f}) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        f'  (fp_rect (start {-bw:.3f} {-bh:.3f}) (end {bw:.3f} {bh:.3f}) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))',
        f'  (fp_rect (start {-cw:.3f} {-ch:.3f}) (end {cw:.3f} {ch:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))',
        f'  (fp_circle (center {pin1[0]:.3f} {pin1[1]:.3f}) (end {pin1[0] + 0.1:.3f} {pin1[1]:.3f}) (stroke (width 0.2) (type solid)) (fill solid) (layer "F.SilkS"))',
    ]
    return '\n'.join(lines + pads + [')']) + '\n'


# Bosch/TDK 2x2 mm LGA-10 (3-2-3-2 layout), top view. The datasheet bottom view
# mirrored about the horizontal axis: pin 1 at the top of the left edge, counter-clockwise.
LGA10_POS = {1: (-1, -0.25), 2: (-1, 0.25), 3: (-0.5, 1), 4: (0, 1), 5: (0.5, 1),
             6: (1, 0.25), 7: (1, -0.25), 8: (0.5, -1), 9: (0, -1), 10: (-0.5, -1)}


def _keepout(half, layer='F.Cu'):
    """Keepout under the body: no tracks, vias or copper pour (pads allowed)."""
    pts = ' '.join(f'(xy {x:.3f} {y:.3f})' for x, y in ((-half, -half), (half, -half), (half, half), (-half, half)))
    return (f'  (zone (net 0) (net_name "") (layers "{layer}") (hatch edge 0.5) (connect_pads (clearance 0))'
            ' (min_thickness 0.25) (filled_areas_thickness no)'
            ' (keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) (footprints allowed))'
            ' (fill (thermal_gap 0.5) (thermal_bridge_width 0.5))'
            f' (polygon (pts {pts})))')


def lga10(name, descr, edge, side_w, side_h, under_body_clear=False):
    """edge: distance from pad centre to body centre; side_w x side_h: side pad size (x, y).
    under_body_clear: no mask, tracks, vias or copper pour under the body (BMP581, DS004 section 8.2)."""
    pads = []
    for n, (fx, fy) in LGA10_POS.items():
        if abs(fx) == 1:
            pads.append(_pad2(n, fx * edge, fy, side_w, side_h))
        else:
            pads.append(_pad2(n, fx, fy * edge, side_h, side_w))
    if under_body_clear:
        # inner area between the pads (pad inner edge ±0.6 mm): keepout ±0.45 mm
        pads.append(_keepout(0.45))
        pads.append('  (fp_rect (start -1.020 -1.020) (end 1.020 1.020) (stroke (width 0) (type solid))'
                    ' (fill solid) (layer "F.Mask"))')
    # The mask-free area under the body is one opening; pads/track exits of different nets
    # share it (covered by the body, by design) -> declared to KiCad.
    attr = 'smd allow_soldermask_bridges' if under_body_clear else 'smd'
    return _fp2(name, descr, pads, (2.0, 2.0), (2.6, 2.6), (-1.35, -0.75), attr=attr)


def bmi088_lga16():
    """Identical to the official KiCad Bosch_LGA-16_4.5x3mm_P0.5mm_LayoutBorder7x1y_ClockwisePinNumbering."""
    pads = []
    for i in range(7):
        pads.append(_pad2(1 + i, -1.5 + 0.5 * i, -1.2625, 0.25, 0.675))
    pads.append(_pad2(8, 2.0125, 0, 0.675, 0.25))
    for i in range(7):
        pads.append(_pad2(9 + i, 1.5 - 0.5 * i, 1.2625, 0.25, 0.675))
    pads.append(_pad2(16, -2.0125, 0, 0.675, 0.25))
    return _fp2('Bosch_LGA-16_4.5x3mm_P0.5mm_ClockwisePinNumbering',
                'Bosch LGA-16 4.5x3 mm (BMI088), identical to LayoutBorder7x1y in the official KiCad library',
                pads, (4.5, 3.0), (5.1, 3.6), (-1.95, -1.6))


def magi2c_qfn28():
    """PNI MagI2C (13156) MLF-28 4x4 mm, 0.4 mm pitch. The centre pad is unconnected and PNI
    recommends not soldering it: the footprint has no centre pad."""
    pads, n = [], 1
    for i in range(7):
        pads.append(_pad2(n, -1.9375, -1.2 + 0.4 * i, 0.875, 0.2)); n += 1
    for i in range(7):
        pads.append(_pad2(n, -1.2 + 0.4 * i, 1.9375, 0.2, 0.875)); n += 1
    for i in range(7):
        pads.append(_pad2(n, 1.9375, 1.2 - 0.4 * i, 0.875, 0.2)); n += 1
    for i in range(7):
        pads.append(_pad2(n, 1.2 - 0.4 * i, -1.9375, 0.2, 0.875)); n += 1
    return _fp2('PNI_MagI2C_MLF-28_4x4mm_P0.4mm',
                'PNI MagI2C ASIC (pn 13156), RM3100 user manual Doc 1017252 figure 3-7; centre pad not soldered',
                pads, (4.0, 4.0), (5.0, 5.0), (-2.2, -2.2))


def pni_sen_xy():
    """Sen-XY-f (pn 13104) sensor coil: manual figure 3-3. Pads 1.40x1.70, centres ±2.9 mm;
    solder paste 0.6x1.2 mm centred on the coil terminal (±2.65 mm); mask opening pad +0.125 mm."""
    m = ' (solder_mask_margin 0.125)'
    pads = [_pad2(1, -2.9, 0, 1.40, 1.70, '"F.Cu" "F.Mask"', m),
            _pad2(2, 2.9, 0, 1.40, 1.70, '"F.Cu" "F.Mask"', m),
            _pad2('', -2.65, 0, 0.60, 1.20, '"F.Paste"'),
            _pad2('', 2.65, 0, 0.60, 1.20, '"F.Paste"')]
    return _fp2('PNI_Sen-XY-f', 'PNI Sen-XY-f sensor coil (pn 13104), RM3100 user manual figure 3-1/3-3. Pad 1 = DRVP terminal',
                pads, (6.0, 2.1), (7.9, 2.6), (-3.9, -1.2))


def pni_sen_z():
    """Sen-Z-f (pn 13101) sensor coil: manual figure 3-4/3-6. Two pads 2.40x1.95, gap 0.40;
    paste 1.66x1.35 aligned to the inner edge. Pad 1 is on the polarity mark side (left in top view)."""
    m = ' (solder_mask_margin 0.125)'
    pads = [_pad2(1, -1.4, 0, 2.40, 1.95, '"F.Cu" "F.Mask"', m),
            _pad2(2, 1.4, 0, 2.40, 1.95, '"F.Cu" "F.Mask"', m),
            _pad2('', -1.03, 0, 1.66, 1.35, '"F.Paste"'),
            _pad2('', 1.03, 0, 1.66, 1.35, '"F.Paste"')]
    return _fp2('PNI_Sen-Z-f', 'PNI Sen-Z-f sensor coil (pn 13101), RM3100 user manual figure 3-4/3-6. Pad 1 = polarity mark side (ZDRVN)',
                pads, (3.88, 2.98), (5.6, 3.5), (-2.75, 1.45))


def pulse_hx1188nl():
    """Pulse HX1188NL (PS-2005.001-G page 3): 16 leads, 1.27 pitch; recommended land pattern
    pads 0.76 x 1.65 mm, row spacing inner 6.86 / outer 10.16 mm (centres ±4.255).
    Body 12.70 x 7.11 mm, 9.40 mm tip to tip. Pin 1 top left, 1-8 down the left, 9-16 up the right.
    4, 5, 12, 13 are internally unconnected (pads soldered, no net)."""
    pads = []
    for i in range(8):
        y = -4.445 + 1.27 * i
        pads.append(_pad2(1 + i, -4.255, y, 1.65, 0.76))
        pads.append(_pad2(16 - i, 4.255, y, 1.65, 0.76))
    pads.sort(key=lambda t: int(t.split('"')[1]))
    pads.append('  (model "${KICAD7_3DMODEL_DIR}/Package_SO.3dshapes/SOIC-16W_7.5x10.3mm_P1.27mm.wrl"'
                ' (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
    return _fp2('Pulse_HX1188NL', 'Pulse HX1188NL 10/100 magnetics, PS-2005.001-G recommended land pattern',
                pads, (7.11, 12.70), (10.66, 13.2), (-5.5, -5.1))


FOOTPRINTS = {
    # BMP581: BST-BMP581-DS004 figure 30 / section 8.2. Pad 0.25x0.275, centre ±0.7625;
    # land pattern +25 µm on every side.
    'Bosch_LGA-10_2x2mm_P0.5mm': lambda: lga10(
        'Bosch_LGA-10_2x2mm_P0.5mm', 'Bosch LGA-10 2x2 mm (BMP581), BST-BMP581-DS004 figure 30; no mask, tracks or vias under the body',
        0.7625, 0.325, 0.30, under_body_clear=True),
    # ICP-20100: DS-000416 figure 19 / table 19. Pad b=0.25, L=0.375 to the body edge;
    # land pattern extended 0.05 outward, 0.025 inward (centre 0.825, length 0.45).
    'TDK_LGA-10_2x2mm_P0.5mm': lambda: lga10(
        'TDK_LGA-10_2x2mm_P0.5mm', 'TDK InvenSense LGA-10 2x2 mm (ICP-20100), DS-000416 figure 19',
        0.825, 0.45, 0.30),
    'Bosch_LGA-16_4.5x3mm_P0.5mm_ClockwisePinNumbering': bmi088_lga16,
    'PNI_MagI2C_MLF-28_4x4mm_P0.4mm': magi2c_qfn28,
    'PNI_Sen-XY-f': pni_sen_xy,
    'PNI_Sen-Z-f': pni_sen_z,
    'Pulse_HX1188NL': pulse_hx1188nl,
}


OBSOLETE = ['LGA-10_2x2mm_P0.5mm', 'Bosch_LGA-16_3x4.5mm_P0.5mm', 'PNI_RM3100_Module']


def build(outdir):
    os.makedirs(outdir, exist_ok=True)
    for name in OBSOLETE:
        p = os.path.join(outdir, name + '.kicad_mod')
        if os.path.exists(p):
            os.remove(p)
    for name, fn in FOOTPRINTS.items():
        open(os.path.join(outdir, name + '.kicad_mod'), 'w', encoding='utf-8').write(fn())
    return list(FOOTPRINTS)


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    print(build(os.path.join(here, '..', 'kicad', 'tulpar.pretty')))
