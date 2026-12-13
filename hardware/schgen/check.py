#!/usr/bin/env python3
"""TULPAR schematic checker (KiCad 7 kicad-cli has no ERC).

Exports the netlist with kicad-cli and checks:
  1. Single-ended (dangling) nets: allowed only on pins marked NC
  2. Every net with a power_in pin needs a driver (power_out or PWR_FLAG)
  3. No net may have more than one push-pull output
  4. Nets made only of inputs (undriven)
  5. FMU pins must be on exactly the nets defined in hwdef.dat
Usage: python3 hardware/schgen/check.py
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
        sys.exit('netlist export failed')
    root = ET.parse(xml_path).getroot()
    comps = {c.get('ref'): c for c in root.iter('comp')}
    nc = {tuple(x.split(':', 1)) for x in design['nc_pins']}
    flagged = set(design['power_flags'])
    errors, warns = [], []
    drivers = {'output', 'power_out'}
    sources = drivers | {'bidirectional', 'tri_state', 'passive', 'open_collector', 'open_emitter'}

    nets = {}
    for net in root.iter('net'):
        name = net.get('name').split('/')[-1]   # sheet prefix on local nets
        nodes = [(n.get('ref'), n.get('pin'), (n.get('pintype') or '').split('+')[0]) for n in net.iter('node')]
        nets[name] = nodes
        refs_real = [n for n in nodes if not n[0].startswith('#')]
        types = Counter(t for _, _, t in refs_real)
        if len(refs_real) == 1:
            ref, pin, _ = refs_real[0]
            if (ref, pin) not in nc:
                errors.append(f'dangling net "{name}": only {ref}.{pin}')
            continue
        if types['power_in'] and not (types['power_out'] or name in flagged):
            errors.append(f'"{name}": has power_in pins but no driver (power_out/PWR_FLAG)')
        if types['output'] + types['power_out'] > 1:
            outs = [f'{r}.{p}' for r, p, t in refs_real if t in drivers]
            errors.append(f'"{name}": multiple outputs: {", ".join(outs)}')
        if types['input'] and not any(types[t] for t in sources) and name not in flagged:
            warns.append(f'"{name}": inputs only, no driver')

    # hwdef consistency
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
            errors.append(f'hwdef mismatch: {gpio} expected "{expected}", schematic has "{got}"')
        else:
            ok += 1

    n_nets = sum(1 for n in nets.values() if len([x for x in n if not x[0].startswith('#')]) > 1)
    print(f'Parts: {len([c for c in comps if not c.startswith("#")])}, connected nets: {n_nets}, '
          f'NC pins: {len(nc)}, hwdef pin matches: {ok}/{len(design["fmu_expected"])}')
    for w in warns:
        print('WARNING:', w)
    for e in errors:
        print('ERROR  :', e)
    if design['verify']:
        print('Custom symbols still to be verified:')
    for v in design['verify']:
        print(f'  - {v["part"]}: {v["note"]}')
    if errors:
        sys.exit(f'{len(errors)} errors')
    print('OK: electrical check passed.')


if __name__ == '__main__':
    main()
