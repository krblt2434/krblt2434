"""TULPAR proje footprint kütüphanesi (hardware/kicad/tulpar.pretty) üreteci.

KiCad 7 kütüphanesinde bulunmayan kılıflar. Ped boyutları IPC-7351 nominal
yoğunluğa göre seçildi; ped numaralandırması sembollerle uyumludur ancak
üretim öncesi datasheet kara deseni (land pattern) ile karşılaştırılmalıdır
(bkz. docs/08-sematik.md doğrulama listesi).
"""
import os


def _pad(num, x, y, w, h, shape='roundrect'):
    return (f'  (pad "{num}" smd {shape} (at {x:.4f} {y:.4f}) (size {w:.3f} {h:.3f})'
            f' (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25))')


def _fp(name, descr, pads, body_w, body_h, extra=''):
    cw, ch = body_w / 2 + 0.25, body_h / 2 + 0.25
    bw, bh = body_w / 2, body_h / 2
    lines = [
        f'(footprint "{name}" (version 20221018) (generator tulpar_pcbgen) (layer "F.Cu")',
        f'  (descr "{descr}")',
        '  (attr smd)',
        f'  (fp_text reference "REF**" (at 0 {-bh - 1.2:.2f}) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        f'  (fp_text value "{name}" (at 0 {bh + 1.2:.2f}) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        f'  (fp_rect (start {-bw:.3f} {-bh:.3f}) (end {bw:.3f} {bh:.3f}) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))',
        f'  (fp_rect (start {-cw:.3f} {-ch:.3f}) (end {cw:.3f} {ch:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))',
        # pin 1 işareti
        f'  (fp_circle (center {-bw - 0.45:.3f} {-bh + 0.2:.3f}) (end {-bw - 0.35:.3f} {-bh + 0.2:.3f}) (stroke (width 0.2) (type solid)) (fill solid) (layer "F.SilkS"))',
    ]
    lines += pads
    if extra:
        lines.append(extra)
    lines.append(')')
    return '\n'.join(lines) + '\n'


def lga_perimeter(name, descr, body_w, body_h, pitch, n_side_lr, n_side_tb, pad_len=0.45, pad_w=0.25):
    """Saat yönünün tersine, sol üstten başlayan çevresel LGA ped dizisi."""
    pads = []
    n = 1
    x_edge, y_edge = body_w / 2 - pad_len / 2 + 0.05, body_h / 2 - pad_len / 2 + 0.05
    # sol kenar, yukarıdan aşağı
    for i in range(n_side_lr):
        y = (i - (n_side_lr - 1) / 2) * pitch
        pads.append(_pad(n, -x_edge, y, pad_len, pad_w)); n += 1
    # alt kenar, soldan sağa
    for i in range(n_side_tb):
        x = (i - (n_side_tb - 1) / 2) * pitch
        pads.append(_pad(n, x, y_edge, pad_w, pad_len)); n += 1
    # sağ kenar, aşağıdan yukarı
    for i in range(n_side_lr):
        y = ((n_side_lr - 1) / 2 - i) * pitch
        pads.append(_pad(n, x_edge, y, pad_len, pad_w)); n += 1
    # üst kenar, sağdan sola
    for i in range(n_side_tb):
        x = ((n_side_tb - 1) / 2 - i) * pitch
        pads.append(_pad(n, x, -y_edge, pad_w, pad_len)); n += 1
    return _fp(name, descr, pads, body_w, body_h)


def module_castellated(name, descr, body_w, body_h, n_per_side, pitch):
    pads = []
    n = 1
    for side in (-1, 1):
        for i in range(n_per_side):
            y = (i - (n_per_side - 1) / 2) * pitch * (1 if side < 0 else -1)
            pads.append(_pad(n, side * (body_w / 2), y, 1.6, 0.8)); n += 1
    return _fp(name, descr, pads, body_w, body_h)


FOOTPRINTS = {
    'LGA-10_2x2mm_P0.5mm': lambda: lga_perimeter(
        'LGA-10_2x2mm_P0.5mm', 'LGA-10 2x2 mm 0.5 mm adım (ICP-20100 / BMP581) - datasheet ile doğrula',
        2.0, 2.0, 0.5, 3, 2),
    'Bosch_LGA-16_3x4.5mm_P0.5mm': lambda: lga_perimeter(
        'Bosch_LGA-16_3x4.5mm_P0.5mm', 'Bosch LGA-16 3x4.5 mm (BMI088) - datasheet ile doğrula',
        3.0, 4.5, 0.5, 6, 2),
    'PNI_RM3100_Module': lambda: module_castellated(
        'PNI_RM3100_Module', 'RM3100 alt montajı (ASIC + 3 bobin) için kenar pedli modül alanı',
        12.0, 9.0, 5, 1.6),
}


def build(outdir):
    os.makedirs(outdir, exist_ok=True)
    for name, fn in FOOTPRINTS.items():
        open(os.path.join(outdir, name + '.kicad_mod'), 'w', encoding='utf-8').write(fn())
    return list(FOOTPRINTS)


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    print(build(os.path.join(here, '..', 'kicad', 'tulpar.pretty')))
