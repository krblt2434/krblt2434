#!/usr/bin/env python3
"""TULPAR şematik denetleyicisi (KiCad 7 kicad-cli'de ERC olmadığı için).

kicad-cli ile netlist dışa aktarır ve şunları denetler:
  1. Tek uçlu (sarkan) ağlar: yalnızca NC işaretli pinlere izin verilir
  2. power_in pini olan her ağın bir sürücüsü olmalı (power_out veya PWR_FLAG)
  3. Bir ağda birden fazla itme-çekme çıkış olmamalı
  4. Yalnızca girişlerden oluşan (sürülmeyen) ağlar
  5. FMU pinleri hwdef.dat ile birebir aynı ağa bağlı olmalı
Kullanım: python3 hardware/schgen/check.py
"""
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = os.environ.get('TULPAR_KICAD_DIR') or os.path.abspath(os.path.join(HERE, '..', 'kicad'))


def main():
    design = json.load(open(os.path.join(KICAD, 'design.json'), encoding='utf-8'))
    xml_path = os.path.join(tempfile.mkdtemp(), 'tulpar.xml')
    r = subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', xml_path,
                        os.path.join(KICAD, 'tulpar.kicad_sch')], capture_output=True, text=True)
    if r.returncode != 0 or 'error' in (r.stdout + r.stderr).lower():
        print(r.stdout, r.stderr)
        sys.exit('netlist dışa aktarılamadı')
    root = ET.parse(xml_path).getroot()
    comps = {c.get('ref'): c for c in root.iter('comp')}
    nc = {tuple(x.split(':', 1)) for x in design['nc_pins']}
    flagged = set(design['power_flags'])
    errors, warns = [], []
    drivers = {'output', 'power_out'}
    sources = drivers | {'bidirectional', 'tri_state', 'passive', 'open_collector', 'open_emitter'}

    nets = {}
    for net in root.iter('net'):
        name = net.get('name').split('/')[-1]   # yerel ağlarda sayfa öneki
        nodes = [(n.get('ref'), n.get('pin'), (n.get('pintype') or '').split('+')[0]) for n in net.iter('node')]
        nets[name] = nodes
        refs_real = [n for n in nodes if not n[0].startswith('#')]
        types = Counter(t for _, _, t in refs_real)
        if len(refs_real) == 1:
            ref, pin, _ = refs_real[0]
            if (ref, pin) not in nc:
                errors.append(f'sarkan ağ "{name}": yalnızca {ref}.{pin}')
            continue
        if types['power_in'] and not (types['power_out'] or name in flagged):
            errors.append(f'"{name}": power_in pinleri var ama sürücü (power_out/PWR_FLAG) yok')
        if types['output'] + types['power_out'] > 1:
            outs = [f'{r}.{p}' for r, p, t in refs_real if t in drivers]
            errors.append(f'"{name}": birden fazla çıkış: {", ".join(outs)}')
        if types['input'] and not any(types[t] for t in sources) and name not in flagged:
            warns.append(f'"{name}": yalnızca girişler, sürücü yok')

    # hwdef tutarlılığı
    fmu_ref = next(r for r, c in comps.items() if c.findtext('value') == 'STM32H753IIK6')
    pin_by_name = {}
    for lp in root.iter('libpart'):
        if lp.get('part') == 'STM32H753IIKx':
            for p in lp.iter('pin'):
                pin_by_name.setdefault(p.get('name'), []).append(p.get('num'))
    pin_net = {}
    for name, nodes in nets.items():
        for ref, pin, _ in nodes:
            if ref == fmu_ref:
                pin_net[pin] = name
    ok = 0
    for gpio, expected in design['fmu_expected'].items():
        nums = pin_by_name.get(gpio) or pin_by_name.get(gpio + '_C')
        got = pin_net.get(nums[0]) if nums else None
        if got != expected:
            errors.append(f'hwdef uyuşmazlığı: {gpio} beklenen "{expected}", şemada "{got}"')
        else:
            ok += 1

    n_nets = sum(1 for n in nets.values() if len([x for x in n if not x[0].startswith('#')]) > 1)
    print(f'Bileşen: {len([c for c in comps if not c.startswith("#")])}, bağlı ağ: {n_nets}, '
          f'NC pin: {len(nc)}, hwdef pin eşleşmesi: {ok}/{len(design["fmu_expected"])}')
    for w in warns:
        print('UYARI :', w)
    for e in errors:
        print('HATA  :', e)
    print('Doğrulanması gereken özel semboller:')
    for v in design['verify']:
        print(f'  - {v["part"]}: {v["note"]}')
    if errors:
        sys.exit(f'{len(errors)} hata')
    print('TAMAM: elektriksel denetim hatasız.')


if __name__ == '__main__':
    main()
