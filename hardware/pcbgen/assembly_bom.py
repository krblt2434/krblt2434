#!/usr/bin/env python3
"""Montaj BOM'u: karttaki gerçek parçalardan, kondansatörlerin bağlı olduğu
ağa göre en düşük gerilim değeri ve dielektrik önerisiyle.

Kullanım: python3 assembly_bom.py <kart.kicad_pcb> <çıktı.csv>
"""
import csv
import re
import sys
from collections import OrderedDict

import pcbnew

# Değeri doğrudan parça numarası olmayan parçalar için üretici parça no.
MPN = {
    'RM3100': 'PNI 13156 (MagI2C ASIC)',
    'Sen-XY-f': 'PNI 13104',
    'Sen-Z-f': 'PNI 13101',
}

# Montajı yapılmayan (lehim köprüsü vb.) footprint'ler
DNP_FP = ('SolderJumper',)


def cap_net_volt(nets):
    """Kondansatörün GND dışı ağlarından gereken en düşük gerilim değeri (V)."""
    need = 6.3
    for n in nets:
        if n.startswith('VBAT3') and not n.endswith('_SENS'):
            need = max(need, 100)
        elif n in ('BUCK_BOOT', 'BUCK_SW'):
            need = max(need, 16)
        elif n.startswith('CAN') and n.endswith('_TERM'):
            need = max(need, 50)
        elif (n.startswith(('VDD_5V_IN', 'VDD_BRICK', '+5V', 'LT_CAS', 'BUCK_VCC'))):
            need = max(need, 10)
    return need


def farads(v):
    m = re.match(r'([\d.]+)\s*([pnu])', v)
    if not m:
        return None
    return float(m.group(1)) * {'p': 1e-12, 'n': 1e-9, 'u': 1e-6}[m.group(2)]


def dielectric(v, nets):
    f = farads(v)
    if f is None:
        return ''
    if f <= 1e-9 or any('OSC' in n or n.startswith('ETH_X') for n in nets):
        return 'C0G/NP0'
    return 'X7R' if f < 4.7e-6 else 'X5R/X7R'


def main(pcb, out):
    b = pcbnew.LoadBoard(pcb)
    rows = OrderedDict()
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith('#'):
            continue
        val = fp.GetValue()
        fpid = fp.GetFPID().GetUniStringLibItemName()
        nets = sorted({p.GetNetname() for p in fp.Pads()} - {'GND', ''})
        volt = diel = ''
        if ref.startswith('C') and not re.match(r'^[A-Z]', val):
            m = re.search(r'/(\d+)\s*k?V', val)
            if m:  # değer gerilimi zaten içeriyor (ör. 100n/100V, 1n/2kV)
                volt = val.split('/')[1]
            else:
                volt = f'{cap_net_volt(nets):g}V'
            diel = dielectric(val, nets)
        smd = not (fp.GetAttributes() & pcbnew.FP_THROUGH_HOLE)
        hole = ref.startswith('H')
        dnp = any(k in fpid for k in DNP_FP)
        tol = '1%' if ref.startswith('R') else ''
        key = (val, fpid, volt, diel)
        r = rows.setdefault(key, {'refs': [], 'smd': smd, 'dnp': dnp, 'tol': tol, 'hole': hole})
        r['refs'].append(ref)

    def refkey(s):
        m = re.match(r'([A-Z_]+)(\d+)', s)
        return (m.group(1), int(m.group(2))) if m else (s, 0)

    with open(out, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['Adet', 'Deger', 'Uretici_Parca_No', 'Kilif', 'Gerilim_min', 'Dielektrik',
                    'Tolerans', 'Montaj', 'Referanslar'])
        for (val, fpid, volt, diel), r in sorted(rows.items(),
                                                 key=lambda kv: refkey(min(kv[1]['refs'], key=refkey))):
            refs = sorted(r['refs'], key=refkey)
            mont = 'Delik (parca yok)' if r['hole'] else 'TAKMA (DNP)' if r['dnp'] else ('SMD ust' if r['smd'] else 'THT')
            w.writerow([len(refs), val, MPN.get(val, ''), fpid, volt, diel, r['tol'], mont,
                        ' '.join(refs)])
    print(f'{out}: {len(rows)} kalem')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
