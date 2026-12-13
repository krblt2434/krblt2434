#!/usr/bin/env python3
"""Generates the docs/04-pin-map.md table from hwdef.dat."""
import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = []
for line in open(os.path.join(ROOT, 'firmware/ardupilot/TulparH7/hwdef.dat')):
    line = line.split('#')[0].strip()
    m = re.match(r'^(P[A-K]\d+)\s+(\S+)\s+(\S+)(.*)$', line)
    if m:
        rows.append((m.group(1), m.group(2), m.group(3), m.group(4).strip()))
rows.sort(key=lambda r: (r[0][1], int(r[0][2:])))
out = ['# 4. STM32H753 Pin Map', '',
       'This table is generated automatically from `firmware/ardupilot/TulparH7/hwdef.dat` (`tools/gen_pinmap.py`). Do not edit by hand.', '',
       f'Total assigned pins: **{len(rows)}**', '',
       '| Pin | Signal | Peripheral / type | Extra |', '|---|---|---|---|']
out += [f'| {a} | `{b}` | {c} | {d} |' for a, b, c, d in rows]
open(os.path.join(ROOT, 'docs/04-pin-map.md'), 'w').write('\n'.join(out) + '\n')
print(f'{len(rows)} pins written')
